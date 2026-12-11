package com.fraudshield.controller;

import com.fraudshield.model.*;
import com.fraudshield.service.FraudDetectionService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;

@RestController
@RequestMapping("/api/v1")
@RequiredArgsConstructor
@Tag(name = "FraudShield API", description = "Détection de fraude pour établissements financiers")
public class FraudController {

    private final FraudDetectionService fraudDetectionService;

    // ── Prédiction ────────────────────────────────────────────

    @PostMapping("/predict")
    @Operation(
        summary = "Analyser une transaction",
        description = "Soumet une transaction au modèle ML correspondant au type d'établissement " +
                      "et retourne la probabilité de fraude avec le niveau de risque."
    )
    public ResponseEntity<PredictionResponse> predict(
            @Valid @RequestBody PredictionRequest request) {
        return ResponseEntity.ok(fraudDetectionService.predict(request));
    }

    // ── Transactions ──────────────────────────────────────────

    @GetMapping("/transactions")
    @Operation(
        summary = "Lister les transactions",
        description = "Retourne toutes les transactions analysées, avec filtre optionnel par type d'établissement."
    )
    public ResponseEntity<List<TransactionSummary>> getTransactions(
            @Parameter(description = "Filtrer par type : banque, assurance, microfinance, dab, mobile_money")
            @RequestParam(required = false) String institutionType) {
        return ResponseEntity.ok(fraudDetectionService.getAllTransactions(institutionType));
    }

    // ── Rapports ──────────────────────────────────────────────

    @GetMapping("/reports")
    @Operation(
        summary = "Rapport statistique global",
        description = "Retourne les statistiques de fraude : taux global, répartition par établissement, " +
                      "montant moyen des fraudes, niveau de risque dominant."
    )
    public ResponseEntity<FraudReport> getReport() {
        return ResponseEntity.ok(fraudDetectionService.getReport());
    }

    // ── Statut des modèles ────────────────────────────────────

    @GetMapping("/models/status")
    @Operation(
        summary = "Statut des modèles ML",
        description = "Vérifie quels modèles sont chargés et disponibles dans le model server Python."
    )
    public ResponseEntity<?> modelsStatus() {
        try {
            org.springframework.web.client.RestTemplate rt = new org.springframework.web.client.RestTemplate();
            Object status = rt.getForObject("http://localhost:5001/models/status", Object.class);
            return ResponseEntity.ok(status);
        } catch (Exception e) {
            return ResponseEntity.status(503).body(
                java.util.Map.of("error", "Model server indisponible", "detail", e.getMessage())
            );
        }
    }
}
