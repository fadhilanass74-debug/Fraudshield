package com.fraudshield.model;

import jakarta.validation.constraints.*;
import lombok.*;

// DTO pour la requête de prédiction
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
class PredictionRequest {

    @NotBlank(message = "Le type d'établissement est obligatoire")
    @Pattern(
        regexp = "banque|assurance|microfinance|dab|mobile_money",
        message = "Type d'établissement invalide"
    )
    private String institutionType;

    @NotNull
    @Positive(message = "Le montant doit être positif")
    private Double amount;

    private String currency   = "XOF";
    private String channel;
    private String country    = "SN";
    private String city;
    private Integer hour      = 12;
    private Integer dayOfWeek = 1;
    private Boolean isNight   = false;
    private Boolean isWeekend = false;

    private Integer txCountLastHour      = 1;
    private Integer txCountLastDay       = 3;
    private Double distanceFromLastTxKm  = 5.0;
    private Double balanceBefore         = 1000.0;
    private Double amountToBalanceRatio;
    private Boolean isNewBeneficiary     = false;
    private Integer failedAttemptsBefore = 0;
    private Boolean deviceChange         = false;
}

// DTO pour la réponse de prédiction
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
class PredictionResponse {
    private String  transactionId;
    private String  institutionType;
    private Boolean isFraud;
    private Double  fraudProbability;
    private String  riskLevel;
    private String  modelUsed;
    private String  message;
}

// DTO résumé pour les listes
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
class TransactionSummary {
    private Long    id;
    private String  transactionId;
    private String  institutionType;
    private Double  amount;
    private String  currency;
    private Boolean isFraud;
    private Double  fraudProbability;
    private String  riskLevel;
    private String  createdAt;
}

// DTO pour le rapport statistique
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
class FraudReport {
    private Long   totalTransactions;
    private Long   totalFrauds;
    private Double fraudRate;
    private Double avgFraudAmount;
    private String topRiskyInstitution;
    private java.util.Map<String, Long> fraudsByInstitution;
    private java.util.Map<String, Long> fraudsByRiskLevel;
}
