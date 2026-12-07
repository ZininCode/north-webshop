package nz.webshop.service;

import nz.webshop.dto.CustomerResponse;
import nz.webshop.dto.ProfileRequest;
import nz.webshop.exception.UnauthorizedException;
import nz.webshop.model.Customer;
import nz.webshop.model.Role;
import nz.webshop.repository.CustomerRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AccountService {
    private static final int MAX_NAME_LENGTH = 120;

    private final CustomerRepository customers;

    public AccountService(CustomerRepository customers) {
        this.customers = customers;
    }

    /** Creates the customer on first sign-in. New customers never get the admin role. */
    @Transactional
    public void register(String issuer, String subject, String email, String fullName) {
        String displayName = fullName == null
                ? "Customer"
                : fullName.substring(0, Math.min(MAX_NAME_LENGTH, fullName.length()));
        customers.register(issuer, subject, email, displayName);
    }

    @Transactional(readOnly = true)
    public CustomerResponse customer(String issuer, String subject) {
        return CustomerResponse.from(find(issuer, subject));
    }

    @Transactional(readOnly = true)
    public long customerId(String issuer, String subject) {
        return find(issuer, subject).getId();
    }

    /** Read from the database on every check, so a role change applies without signing in again. */
    @Transactional(readOnly = true)
    public boolean isAdmin(String issuer, String subject) {
        return customers.findByIssuerAndSubject(issuer, subject)
                .map(customer -> customer.getRole() == Role.ADMIN)
                .orElse(false);
    }

    @Transactional
    public CustomerResponse updateProfile(long customerId, ProfileRequest request) {
        Customer customer = customers.findById(customerId)
                .orElseThrow(() -> new UnauthorizedException("Account unavailable."));
        customer.updateProfile(request.displayName().trim(), request.recipient().trim(), request.address().trim());
        return CustomerResponse.from(customer);
    }

    private Customer find(String issuer, String subject) {
        return customers.findByIssuerAndSubject(issuer, subject)
                .orElseThrow(() -> new UnauthorizedException("Account unavailable."));
    }
}
