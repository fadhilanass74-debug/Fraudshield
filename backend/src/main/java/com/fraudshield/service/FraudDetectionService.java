package com.fraudshield.service;

import com.fraudshield.model.*;
import com.fraudshield.repository.TransactionRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Slf4j
public class FraudDetectionService {

    private final TransactionRepository transactionRepository;
    private final RestTemplate restTemplate;

    @Value("${fraudshield.model-server.url}")
    private String modelServerUrl;

    /**
     * Envoie une transaction au model server Python et persiste le résultat.
     */
    public PredictionResponse predict(PredictionRequest req) {
        // Calcul du ratio montant/solde si non fourni
        if (req.getAmountToBalanceRatio() == null && req.getBalanceBefore() != null) {
            req.setAmountToBalanceRatio(req.getAmount() / (req.getBalanceBefore() + 1));
        }

        // Appel au model server Flask
        Map<String, Object> payload = buildPayload(req);
        PredictionResponse mlResponse;

        try {
            @SuppressWarnings("unchecked")
            Map<String, Object> mlResult = restTemplate.postForObject(
                modelServerUrl + "/predict", payload, Map.class
            );
            mlResponse = mapToResponse(mlResult);
        } catch (Exception e) {
            log.error("Erreur model server : {}", e.getMessage());
            throw new RuntimeException("Le service de prédiction ML est indisponible. Assurez-vous que serve_model.py tourne sur le port 5001.");
        }

        // Persistance en base
        Transaction tx = buildTransaction(req, mlResponse);
        transactionRepository.save(tx);
        log.info("Transaction {} — {} (prob: {})",
            tx.getTransactionId(), mlResponse.getRiskLevel(), mlResponse.getFraudProbability());

        return mlResponse;
    }

    /**
     * Toutes les transactions, avec filtre optionnel par type d'établissement.
     */
    public List<TransactionSummary> getAllTransactions(String institutionType) {
        List<Transaction> txs = (institutionType == null)
            ? transactionRepository.findAll()
            : transactionRepository.findByInstitutionType(institutionType);

        return txs.stream().map(this::toSummary).collect(Collectors.toList());
    }

    /**
     * Rapport statistique global.
     */
    public FraudReport getReport() {
        long total  = transactionRepository.count();
        long frauds = transactionRepository.countByIsFraudTrue();

        // Fraudes par établissement
        Map<String, Long> byInst = new LinkedHashMap<>();
        transactionRepository.countByInstitutionType().forEach(row ->
            byInst.put((String) row[0], (Long) row[2])
        );

        // Fraudes par niveau de risque
        Map<String, Long> byRisk = new LinkedHashMap<>();
        transactionRepository.countByRiskLevel().forEach(row ->
            byRisk.put((String) row[0], (Long) row[1])
        );

        String topRisky = byInst.entrySet().stream()
            .max(Map.Entry.comparingByValue())
            .map(Map.Entry::getKey)
            .orElse("N/A");

        return FraudReport.builder()
            .totalTransactions(total)
            .totalFrauds(frauds)
            .fraudRate(total > 0 ? (double) frauds / total : 0.0)
            .avgFraudAmount(transactionRepository.avgFraudAmount())
            .topRiskyInstitution(topRisky)
            .fraudsByInstitution(byInst)
            .fraudsByRiskLevel(byRisk)
            .build();
    }

    // ── Helpers privés ────────────────────────────────────────

    private Map<String, Object> buildPayload(PredictionRequest req) {
        Map<String, Object> m = new HashMap<>();
        m.put("institution_type",          req.getInstitutionType());
        m.put("amount",                    req.getAmount());
        m.put("currency",                  req.getCurrency());
        m.put("channel",                   req.getChannel());
        m.put("country",                   req.getCountry());
        m.put("hour",                      req.getHour());
        m.put("day_of_week",               req.getDayOfWeek());
        m.put("is_night",                  req.getIsNight() ? 1 : 0);
        m.put("is_weekend",                req.getIsWeekend() ? 1 : 0);
        m.put("tx_count_last_hour",        req.getTxCountLastHour());
        m.put("tx_count_last_day",         req.getTxCountLastDay());
        m.put("distance_from_last_tx_km",  req.getDistanceFromLastTxKm());
        m.put("balance_before",            req.getBalanceBefore());
        m.put("amount_to_balance_ratio",   req.getAmountToBalanceRatio());
        m.put("is_new_beneficiary",        req.getIsNewBeneficiary() ? 1 : 0);
        m.put("failed_attempts_before",    req.getFailedAttemptsBefore());
        m.put("device_change",             req.getDeviceChange() ? 1 : 0);
        return m;
    }

    @SuppressWarnings("unchecked")
    private PredictionResponse mapToResponse(Map<String, Object> ml) {
        return PredictionResponse.builder()
            .transactionId((String) ml.get("transaction_id"))
            .institutionType((String) ml.get("institution_type"))
            .isFraud(Boolean.TRUE.equals(ml.get("is_fraud")) || Integer.valueOf(1).equals(ml.get("is_fraud")))
            .fraudProbability(((Number) ml.get("fraud_probability")).doubleValue())
            .riskLevel((String) ml.get("risk_level"))
            .modelUsed((String) ml.get("model_used"))
            .message("Prédiction effectuée avec succès")
            .build();
    }

    private Transaction buildTransaction(PredictionRequest req, PredictionResponse res) {
        return Transaction.builder()
            .institutionType(req.getInstitutionType())
            .amount(req.getAmount())
            .currency(req.getCurrency())
            .channel(req.getChannel())
            .country(req.getCountry())
            .city(req.getCity())
            .hour(req.getHour())
            .dayOfWeek(req.getDayOfWeek())
            .isNight(req.getIsNight())
            .isWeekend(req.getIsWeekend())
            .txCountLastHour(req.getTxCountLastHour())
            .txCountLastDay(req.getTxCountLastDay())
            .distanceFromLastTxKm(req.getDistanceFromLastTxKm())
            .balanceBefore(req.getBalanceBefore())
            .amountToBalanceRatio(req.getAmountToBalanceRatio())
            .isNewBeneficiary(req.getIsNewBeneficiary())
            .failedAttemptsBefore(req.getFailedAttemptsBefore())
            .deviceChange(req.getDeviceChange())
            .isFraud(res.getIsFraud())
            .fraudProbability(res.getFraudProbability())
            .riskLevel(res.getRiskLevel())
            .modelUsed(res.getModelUsed())
            .build();
    }

    private TransactionSummary toSummary(Transaction tx) {
        return TransactionSummary.builder()
            .id(tx.getId())
            .transactionId(tx.getTransactionId())
            .institutionType(tx.getInstitutionType())
            .amount(tx.getAmount())
            .currency(tx.getCurrency())
            .isFraud(tx.getIsFraud())
            .fraudProbability(tx.getFraudProbability())
            .riskLevel(tx.getRiskLevel())
            .createdAt(tx.getCreatedAt() != null ? tx.getCreatedAt().toString() : null)
            .build();
    }
}
