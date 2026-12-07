package nz.webshop.dto;

import nz.webshop.model.Customer;
import nz.webshop.model.Role;

public record CustomerResponse(Long id, String email, String displayName, Role role, String recipient,
                               String address) {
    public static CustomerResponse from(Customer customer) {
        return new CustomerResponse(customer.getId(), customer.getEmail(), customer.getDisplayName(),
                customer.getRole(), customer.getRecipient(), customer.getAddress());
    }
}
