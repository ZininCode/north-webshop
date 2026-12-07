package nz.webshop.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

public record OrderStatusRequest(@NotBlank @Pattern(regexp = "SHIPPED|CANCELLED") String status) {}
