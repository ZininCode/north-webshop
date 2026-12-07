package nz.webshop.model;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;
import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;

@Entity
@Table(name = "shop_orders")
public class Order {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "customer_id", nullable = false)
    private Long customerId;

    /** Client-generated key that makes a repeated checkout submission return the same order. */
    @Column(name = "request_key", nullable = false, length = 36)
    private String requestKey;

    /** Fingerprint of the submitted cart, so a reused key with a different cart is rejected. */
    @Column(name = "request_hash", nullable = false, length = 64)
    private String requestHash;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private OrderStatus status;

    @Column(nullable = false, length = 120)
    private String recipient;

    @Column(nullable = false, length = 500)
    private String address;

    @Column(nullable = false, precision = 16, scale = 2)
    private BigDecimal total;

    @Column(nullable = false, length = 3)
    private String currency;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    @OneToMany(mappedBy = "order", cascade = CascadeType.PERSIST)
    @OrderBy("productId")
    private List<OrderLine> lines = new ArrayList<>();

    protected Order() {}

    public Order(long customerId, String requestKey, String requestHash, String recipient, String address) {
        this.customerId = customerId;
        this.requestKey = requestKey;
        this.requestHash = requestHash;
        this.recipient = recipient;
        this.address = address;
        this.status = OrderStatus.PLACED;
        this.total = BigDecimal.ZERO;
        this.currency = Product.CURRENCY;
        this.createdAt = Instant.now().truncatedTo(ChronoUnit.MICROS);
    }

    public Long getId() { return id; }
    public Long getCustomerId() { return customerId; }
    public String getRequestHash() { return requestHash; }
    public OrderStatus getStatus() { return status; }
    public String getRecipient() { return recipient; }
    public String getAddress() { return address; }
    public BigDecimal getTotal() { return total; }
    public String getCurrency() { return currency; }
    public Instant getCreatedAt() { return createdAt; }
    public List<OrderLine> getLines() { return lines; }

    /** Copies the product's current name and price, so later product edits do not change the order. */
    public void addLine(Product product, int quantity) {
        lines.add(new OrderLine(this, product.getId(), product.getName(), product.getPrice(), quantity));
        total = total.add(product.getPrice().multiply(BigDecimal.valueOf(quantity)));
    }

    public void setStatus(OrderStatus status) {
        this.status = status;
    }
}
