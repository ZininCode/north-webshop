package nz.webshop.catalogue;

import java.math.BigDecimal;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class CatalogueServiceTest {
    @Test
    void searchTreatsWildcardsAsLiteralText() {
        assertThat(CatalogueService.escapeLike("100%_ready!")) .isEqualTo("100!%!_ready!!");
    }

    @Test
    void decimalDtoPreservesCentsAndLargeValues() {
        var product = mock(Product.class);
        var category = mock(Category.class);
        when(product.getCategory()).thenReturn(category);
        when(product.getPrice()).thenReturn(new BigDecimal("9999999999.99"));
        assertThat(CatalogueDtos.ProductView.from(product).price()).isEqualTo("9999999999.99");
    }

    @Test
    void unknownCategoryDoesNotSilentlyReturnTheWholeCatalogue() {
        var products = mock(ProductRepository.class);
        var categories = mock(CategoryRepository.class);
        var service = new CatalogueService(products, categories);
        assertThatThrownBy(() -> service.products("", 999L, 0, 12))
                .isInstanceOfSatisfying(ResponseStatusException.class,
                        error -> assertThat(error.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND));
        verifyNoInteractions(products);
    }
}
