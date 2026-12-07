package nz.webshop.dto;

import java.math.BigDecimal;
import nz.webshop.model.Category;
import nz.webshop.model.Product;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class ProductResponseTest {
    @Test
    void priceKeepsCentsAndLargeValues() {
        var product = mock(Product.class);
        when(product.getCategory()).thenReturn(mock(Category.class));
        when(product.getPrice()).thenReturn(new BigDecimal("9999999999.99"));
        assertThat(ProductResponse.from(product).price()).isEqualTo("9999999999.99");
    }
}
