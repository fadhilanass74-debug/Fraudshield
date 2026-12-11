package com.fraudshield.model;

import jakarta.persistence.*;
import jakarta.validation.constraints.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "transactions")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Transaction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(unique = true)
    private String transactionId;

    @NotBlank
    @Column(nullable = false)
    private String institutionType;  // banque, assurance, microfinance, dab, mobile_money

    @NotNull
    @Positive
    private Double amount;

    private String currency;
    private String channel;
    private String country;
    private String city;

    // Features temporelles
    private Integer hour;
    private Integer dayOfWeek;
    private Boolean isNight;
    private Boolean isWeekend;

    // Features comportementales
    private Integer txCountLastHour;
    private Integer txCountLastDay;
    private Double distanceFromLastTxKm;
    private Double balanceBefore;
    private Double amountToBalanceRatio;
    private Boolean isNewBeneficiary;
    private Integer failedAttemptsBefore;
    private Boolean deviceChange;

    // Résultat de la prédiction ML
    private Boolean isFraud;
    private Double fraudProbability;
    private String riskLevel;       // FAIBLE, MOYEN, ÉLEVÉ, CRITIQUE
    private String modelUsed;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        this.createdAt = LocalDateTime.now();
        if (this.transactionId == null) {
            this.transactionId = "TXN-" + System.currentTimeMillis();
        }
    }
}
