package nz.webshop.dto;

import java.math.BigDecimal;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.assertThat;

class ProductRequestTest {
    private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

    private boolean imagePathIsValid(String imagePath) {
        var request = new ProductRequest("Mug", "A mug", new BigDecimal("1.00"), 1, imagePath, 1L, null);
        return validator.validateProperty(request, "imagePath").isEmpty();
    }

    @Test
    void imagePathMustStayInsideAssets() {
        assertThat(imagePathIsValid("/assets/mug.svg")).isTrue();
        assertThat(imagePathIsValid("/assets/product-photos/midi-dress.png")).isTrue();
        assertThat(imagePathIsValid("/assets/../index.html")).isFalse();
        assertThat(imagePathIsValid("/assets/photos/../../secret")).isFalse();
        assertThat(imagePathIsValid("https://example.invalid/mug.svg")).isFalse();
    }
}
