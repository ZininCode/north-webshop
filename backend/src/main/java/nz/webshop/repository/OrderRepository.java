package nz.webshop.repository;

import java.util.List;
import java.util.Optional;
import jakarta.persistence.LockModeType;
import nz.webshop.model.Order;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

public interface OrderRepository extends JpaRepository<Order, Long> {
    Optional<Order> findByCustomerIdAndRequestKey(long customerId, String requestKey);

    Optional<Order> findByIdAndCustomerId(long id, long customerId);

    boolean existsByLinesProductId(long productId);

    List<Order> findByCustomerIdOrderByIdDesc(long customerId, Pageable pageable);

    List<Order> findAllByOrderByIdDesc(Pageable pageable);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select o from Order o where o.id = :id")
    Optional<Order> findByIdForUpdate(long id);
}
