package nz.webshop.dto;

import java.math.BigDecimal;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

/**
 * expectedStock is the stock the admin saw when opening the edit form; it is required when editing.
 * imagePath must point inside /assets and may not contain "..".
 */
public record ProductRequest(
        @NotBlank @Size(max = 120) String name,
        @NotBlank @Size(max = 2000) String description,
        @NotNull @DecimalMin("0.00") @DecimalMax("9999999999.99") @Digits(integer = 10, fraction = 2) BigDecimal price,
        @Min(0) @Max(1000000) int stock,
        @NotBlank @Size(max = 200) @Pattern(regexp = "/assets/(?!.*\\.\\.)[a-zA-Z0-9/_.-]+") String imagePath,
        @NotNull @Positive Long categoryId,
        @Min(0) Integer expectedStock) {}
