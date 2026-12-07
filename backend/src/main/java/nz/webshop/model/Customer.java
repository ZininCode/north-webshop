package nz.webshop.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/** A Google account that has signed in. Issuer and subject identify it; email does not. */
@Entity
@Table(name = "customers")
public class Customer {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 200)
    private String issuer;

    @Column(nullable = false, length = 200)
    private String subject;

    @Column(nullable = false, length = 254)
    private String email;

    @Column(name = "display_name", nullable = false, length = 120)
    private String displayName;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Role role;

    @Column(nullable = false, length = 120)
    private String recipient;

    @Column(nullable = false, length = 500)
    private String address;

    protected Customer() {}

    public Long getId() { return id; }
    public String getEmail() { return email; }
    public String getDisplayName() { return displayName; }
    public Role getRole() { return role; }
    public String getRecipient() { return recipient; }
    public String getAddress() { return address; }

    public void updateProfile(String displayName, String recipient, String address) {
        this.displayName = displayName;
        this.recipient = recipient;
        this.address = address;
    }
}
