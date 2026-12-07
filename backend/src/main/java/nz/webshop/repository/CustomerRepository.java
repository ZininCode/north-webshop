package nz.webshop.repository;

import java.util.Optional;
import jakarta.persistence.LockModeType;
import nz.webshop.model.Customer;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

public interface CustomerRepository extends JpaRepository<Customer, Long> {
    Optional<Customer> findByIssuerAndSubject(String issuer, String subject);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from Customer c where c.id = :id")
    Optional<Customer> findByIdForUpdate(long id);

    /** A single upsert, so two simultaneous first sign-ins cannot create duplicate customers. */
    @Modifying
    @Query(value = """
            INSERT INTO customers (issuer, subject, email, display_name)
            VALUES (:issuer, :subject, :email, :displayName) AS incoming
            ON DUPLICATE KEY UPDATE email = incoming.email
            """, nativeQuery = true)
    void register(String issuer, String subject, String email, String displayName);
}
