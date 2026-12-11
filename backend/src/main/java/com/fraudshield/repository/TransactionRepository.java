package com.fraudshield.repository;

import com.fraudshield.model.Transaction;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Optional;

@Repository
public interface TransactionRepository extends JpaRepository<Transaction, Long> {

    Optional<Transaction> findByTransactionId(String transactionId);

    List<Transaction> findByInstitutionType(String institutionType);

    List<Transaction> findByIsFraudTrue();

    List<Transaction> findByRiskLevel(String riskLevel);

    @Query("SELECT t FROM Transaction t WHERE t.isFraud = true ORDER BY t.fraudProbability DESC")
    List<Transaction> findTopFrauds();

    @Query("SELECT t.institutionType, COUNT(t), SUM(CASE WHEN t.isFraud = true THEN 1 ELSE 0 END) " +
           "FROM Transaction t GROUP BY t.institutionType")
    List<Object[]> countByInstitutionType();

    @Query("SELECT t.riskLevel, COUNT(t) FROM Transaction t GROUP BY t.riskLevel")
    List<Object[]> countByRiskLevel();

    @Query("SELECT AVG(t.amount) FROM Transaction t WHERE t.isFraud = true")
    Double avgFraudAmount();

    long countByIsFraudTrue();
}
