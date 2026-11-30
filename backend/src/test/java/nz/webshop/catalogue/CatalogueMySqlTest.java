package nz.webshop.catalogue;

import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.jdbc.core.JdbcTemplate;
import org.flywaydb.core.Flyway;
import org.springframework.dao.DataAccessException;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@Tag("mysql")
@SpringBootTest
@AutoConfigureMockMvc
class CatalogueMySqlTest {
    @Autowired MockMvc mvc;
    @Autowired JdbcTemplate jdbc;
    @Autowired Flyway flyway;

    @Test
    void anonymousReadinessChecksTheRealIsolatedMySql() throws Exception {
        mvc.perform(get("/api/health")).andExpect(status().isOk())
                .andExpect(content().json("{\"status\":\"UP\"}", true))
                .andExpect(header().string("Cache-Control", "no-store"));
    }

    @DynamicPropertySource
    static void database(DynamicPropertyRegistry registry) {
        if (Boolean.getBoolean("webshop.test.isolatedMysql")) {
            var mysql = IsolatedMySql.start();
            registry.add("spring.datasource.url", mysql::url);
            registry.add("spring.datasource.username", () -> "webshop_test");
            registry.add("spring.datasource.password", mysql::password);
        } else {
            registry.add("spring.datasource.url", () -> System.getenv("WEBSHOP_TEST_DB_URL"));
            registry.add("spring.datasource.username", () -> System.getenv("WEBSHOP_TEST_DB_USERNAME"));
            registry.add("spring.datasource.password", () -> System.getenv("WEBSHOP_TEST_DB_PASSWORD"));
        }
        registry.add("spring.flyway.locations", () -> "classpath:db/migration,classpath:db/local");
    }

    @Test
    void migrationsSeedAndValidateAnActualMySqlSchema() throws Exception {
        assertThat(jdbc.queryForObject("SELECT COUNT(*) FROM flyway_schema_history WHERE success = 1", Integer.class)).isGreaterThanOrEqualTo(2);
        mvc.perform(get("/api/products/1")).andExpect(status().isOk())
                .andExpect(jsonPath("$.price").value("24.90"))
                .andExpect(jsonPath("$.currency").value("NZD"))
                .andExpect(jsonPath("$.category.name").value("Home & living"));
    }

    @Test
    void searchCategoryAndPaginationCombineAndWildcardsAreLiteral() throws Exception {
        mvc.perform(get("/api/products").param("q", "BOTTLE").param("categoryId", "2"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.totalItems").value(2));
        mvc.perform(get("/api/products").param("q", "BOTTLE").param("categoryId", "1"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.totalItems").value(0));
        mvc.perform(get("/api/products").param("q", "%"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.totalItems").value(0));
        mvc.perform(get("/api/products").param("q", "_"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.totalItems").value(0));
        mvc.perform(get("/api/products").param("size", "2").param("page", "1"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.items.length()").value(2))
                .andExpect(jsonPath("$.totalPages").value(7));
    }

    @Test
    void databaseRejectsNegativePricesAndStockAndMigrationsAreRepeatable() {
        assertThatThrownBy(() -> jdbc.update("UPDATE products SET stock = -1 WHERE id = 1"))
                .isInstanceOf(DataAccessException.class).hasMessageContaining("ck_product_stock");
        assertThatThrownBy(() -> jdbc.update("UPDATE products SET price = -0.01 WHERE id = 1"))
                .isInstanceOf(DataAccessException.class).hasMessageContaining("ck_product_price");
        flyway.validate();
        assertThat(flyway.migrate().migrationsExecuted).isZero();
        assertThat(jdbc.queryForObject("SELECT COUNT(*) FROM products", Integer.class)).isEqualTo(14);
    }

    @Test
    void fashionCategoriesHaveEightPhotographicProducts() throws Exception {
        mvc.perform(get("/api/categories")).andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(8));
        mvc.perform(get("/api/products").param("categoryId", "6"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.totalItems").value(2));
        mvc.perform(get("/api/products/13")).andExpect(status().isOk())
                .andExpect(jsonPath("$.name").value("Clay wrap midi dress"))
                .andExpect(jsonPath("$.category.name").value("Dresses"))
                .andExpect(jsonPath("$.price").value("109.00"))
                .andExpect(jsonPath("$.imagePath").value("/assets/product-photos/midi-dress.png"));
        assertThat(jdbc.queryForObject("SELECT COUNT(*) FROM products WHERE id BETWEEN 7 AND 14", Integer.class)).isEqualTo(8);
    }

    @Test
    void missingItemsAre404AndOutOfStockProductsRemainVisible() throws Exception {
        mvc.perform(get("/api/products/999999")).andExpect(status().isNotFound());
        mvc.perform(get("/api/products").param("categoryId", "999999")).andExpect(status().isNotFound());
        mvc.perform(get("/api/products/5")).andExpect(status().isOk()).andExpect(jsonPath("$.stock").value(0));
    }
}
