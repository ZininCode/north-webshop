package nz.webshop.service;

import nz.webshop.repository.CategoryRepository;
import nz.webshop.repository.ProductRepository;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class ProductServiceTest {
    @Test
    void searchTreatsWildcardsAsLiteralText() {
        assertThat(ProductService.escapeLike("100%_ready!")).isEqualTo("100!%!_ready!!");
    }

    @Test
    void unknownCategoryDoesNotSilentlyReturnAllProducts() {
        var products = mock(ProductRepository.class);
        var categories = mock(CategoryRepository.class);
        var service = new ProductService(products, categories);
        assertThatThrownBy(() -> service.products("", 999L, 0, 12))
                .isInstanceOfSatisfying(ResponseStatusException.class,
                        error -> assertThat(error.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND));
        verifyNoInteractions(products);
    }
}
