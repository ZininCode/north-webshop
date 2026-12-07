package nz.webshop.dto;

import com.fasterxml.jackson.annotation.JsonInclude;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record AuthStatusResponse(boolean authenticated, boolean loginAvailable, CustomerResponse customer) {}
