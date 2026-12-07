package nz.webshop.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record ProfileRequest(@NotBlank @Size(max = 120) String displayName,
                             @NotBlank @Size(max = 120) String recipient,
                             @NotBlank @Size(max = 500) String address) {}
