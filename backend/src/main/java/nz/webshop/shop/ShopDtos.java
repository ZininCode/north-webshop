package nz.webshop.shop;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.math.BigDecimal;
import java.util.List;

public final class ShopDtos {
    private ShopDtos() {}
    public record CategoryInput(@NotBlank @Size(max=80) String name) {}
    public record ProductInput(@NotBlank @Size(max=120) String name, @NotBlank @Size(max=2000) String description,
        @NotNull @DecimalMin("0.00") @DecimalMax("9999999999.99") @Digits(integer=10,fraction=2) BigDecimal price,
        @Min(0) @Max(1000000) int stock,
        @NotBlank @Size(max=200) @Pattern(regexp="/assets/[a-zA-Z0-9/_.-]+") String imagePath,
        @NotNull @Positive Long categoryId, @Min(0) Integer expectedStock) {}
    public record State(@NotBlank @Pattern(regexp="SHIPPED|CANCELLED") String status) {}
}
