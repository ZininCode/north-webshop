package nz.webshop;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import tools.jackson.databind.ObjectMapper;
import nz.webshop.dto.CheckoutLineRequest;
import nz.webshop.dto.CheckoutRequest;
import nz.webshop.exception.ConflictException;
import nz.webshop.exception.InvalidRequestException;
import nz.webshop.model.OrderStatus;
import nz.webshop.service.AccountService;
import nz.webshop.service.OrderService;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.OidcLoginRequestPostProcessor;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** Checkout, accounts and admin management against an isolated MySQL database with synthetic data. */
@Tag("mysql")
@SpringBootTest(properties = {
        "spring.security.oauth2.client.registration.google.client-id=synthetic-client-id",
        "spring.security.oauth2.client.registration.google.client-secret=synthetic-client-secret",
        "spring.security.oauth2.client.registration.google.scope=openid,profile,email",
        "spring.security.oauth2.client.registration.google.redirect-uri=http://127.0.0.1:3000/login/oauth2/code/google"})
@AutoConfigureMockMvc
class SignedInApiMySqlTest {
    @Autowired JdbcTemplate db;
    @Autowired OrderService orders;
    @Autowired AccountService accounts;
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper json;
    long customer;
    long other;

    @DynamicPropertySource
    static void database(DynamicPropertyRegistry registry) {
        IsolatedMySql.configure(registry);
    }

    @BeforeEach
    void setup() {
        resetData();
        db.update("UPDATE products SET stock = 0 WHERE id = 5");
        customer = customer("alice");
        other = customer("bob");
    }

    @AfterEach
    void cleanup() {
        resetData();
        db.update("""
                DELETE FROM products
                WHERE category_id IN (SELECT id FROM categories WHERE name = 'Synthetic new category')""");
        db.update("DELETE FROM categories WHERE name = 'Synthetic new category'");
    }

    @Test
    void totalsSnapshotsAndRetryAreExact() {
        var cart = cart(line(1, 3), line(2, 1));
        var placed = orders.checkout(customer, cart);
        assertThat(placed.total()).isEqualTo("153.70");
        assertThat(stock(1)).isEqualTo(15);

        db.update("UPDATE products SET price = 99.99 WHERE id = 1");
        assertThat(orders.checkout(customer, cart).id()).isEqualTo(placed.id());
        assertThat(stock(1)).isEqualTo(15);
        assertThat(orders.customerOrder(customer, placed.id()).total()).isEqualTo("153.70");
        assertThatThrownBy(() -> orders.checkout(customer, cart(cart.requestKey(), line(1, 2))))
                .isInstanceOf(ConflictException.class).hasMessageContaining("different order");
    }

    @Test
    void aFailedLineRollsBackTheWholeOrderAndStock() {
        assertThatThrownBy(() -> orders.checkout(customer, cart(line(1, 2), line(5, 1))))
                .isInstanceOf(ConflictException.class);
        assertThat(stock(1)).isEqualTo(18);
        assertThat(count("shop_orders")).isZero();
        assertThatThrownBy(() -> orders.checkout(customer, cart(line(1, 1), line(1, 1))))
                .isInstanceOf(InvalidRequestException.class);
    }

    @Test
    void aDatabaseFailureAfterTheFirstStockDeductionRollsBackAllWrites() {
        db.execute("""
                CREATE TRIGGER fail_synthetic_order_line BEFORE INSERT ON order_lines FOR EACH ROW
                BEGIN
                    IF NEW.product_id = 2 THEN
                        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Synthetic checkout failure';
                    END IF;
                END""");
        try {
            assertThatThrownBy(() -> orders.checkout(customer, cart(line(1, 2), line(2, 1))))
                    .isInstanceOf(DataAccessException.class);
            assertThat(stock(1)).isEqualTo(18);
            assertThat(stock(2)).isEqualTo(7);
            assertThat(count("shop_orders")).isZero();
            assertThat(count("order_lines")).isZero();
        } finally {
            db.execute("DROP TRIGGER fail_synthetic_order_line");
        }
    }

    @Test
    void ownershipCsrfAndAdministratorBoundaries() throws Exception {
        long id = orders.checkout(customer, cart(line(1, 1))).id();
        mvc.perform(get("/api/orders/" + id).with(login("bob"))).andExpect(status().isNotFound());
        mvc.perform(post("/api/orders/" + id + "/cancel").with(login("bob")).with(csrf()))
                .andExpect(status().isNotFound());
        mvc.perform(get("/api/admin/products").with(login("alice"))).andExpect(status().isForbidden());
        mvc.perform(put("/api/account").with(login("alice")).contentType("application/json").content("{}"))
                .andExpect(status().isForbidden());
        mvc.perform(post("/api/orders").with(login("alice")).with(csrf()).contentType("application/json")
                .content(json.writeValueAsString(cart(line(1, 0))))).andExpect(status().isBadRequest());

        db.update("UPDATE customers SET role = 'ADMIN' WHERE id = ?", customer);
        mvc.perform(get("/api/admin/orders/" + id).with(login("alice"))).andExpect(status().isOk());
        mvc.perform(get("/api/admin/products").with(login("alice"))).andExpect(status().isOk());
        mvc.perform(get("/api/auth/me").with(login("alice"))).andExpect(jsonPath("$.customer.role").value("ADMIN"));
    }

    @Test
    void productToOrderAndAdminManagement() throws Exception {
        mvc.perform(get("/api/products/1")).andExpect(status().isOk());
        var result = mvc.perform(post("/api/orders").with(login("alice")).with(csrf()).contentType("application/json")
                        .content(json.writeValueAsString(cart(line(1, 2)))))
                .andExpect(status().isOk()).andExpect(jsonPath("$.total").value("49.80")).andReturn();
        long orderId = json.readTree(result.getResponse().getContentAsString()).get("id").asLong();
        mvc.perform(get("/api/orders").with(login("alice"))).andExpect(jsonPath("$[0].id").value(orderId));

        db.update("UPDATE customers SET role = 'ADMIN' WHERE id = ?", other);
        String product = """
                {"name":"Edited mug","description":"Synthetic product","price":"30.00","stock":18,
                 "expectedStock":18,"imagePath":"/assets/mug.svg","categoryId":1}""";
        mvc.perform(put("/api/admin/products/1").with(login("bob")).with(csrf()).contentType("application/json")
                .content(product)).andExpect(status().isConflict());
        mvc.perform(put("/api/admin/products/1").with(login("bob")).with(csrf()).contentType("application/json")
                .content(product.replace("\"expectedStock\":18", "\"expectedStock\":16"))).andExpect(status().isOk());
        mvc.perform(get("/api/orders/" + orderId).with(login("alice")))
                .andExpect(jsonPath("$.lines[0].unitPrice").value("24.90"))
                .andExpect(jsonPath("$.lines[0].name").value("Harbour ceramic mug"));
        mvc.perform(delete("/api/admin/products/1").with(login("bob")).with(csrf())).andExpect(status().isConflict());

        mvc.perform(post("/api/admin/categories").with(login("bob")).with(csrf()).contentType("application/json")
                .content("{\"name\":\"Synthetic new category\"}")).andExpect(status().isOk());
        long category = db.queryForObject(
                "SELECT id FROM categories WHERE name = 'Synthetic new category'", Long.class);
        mvc.perform(post("/api/admin/products").with(login("bob")).with(csrf()).contentType("application/json")
                .content(product.replace("\"categoryId\":1", "\"categoryId\":" + category))).andExpect(status().isOk());
        long newProduct = db.queryForObject("SELECT id FROM products WHERE category_id = ?", Long.class, category);
        mvc.perform(delete("/api/admin/products/" + newProduct).with(login("bob")).with(csrf()))
                .andExpect(status().isOk());
        mvc.perform(delete("/api/admin/categories/" + category).with(login("bob")).with(csrf()))
                .andExpect(status().isOk());
        mvc.perform(put("/api/admin/orders/" + orderId + "/status").with(login("bob")).with(csrf())
                        .contentType("application/json").content("{\"status\":\"SHIPPED\"}"))
                .andExpect(jsonPath("$.status").value("SHIPPED"));
    }

    @Test
    void adminErrorsExplainWhatWentWrong() throws Exception {
        db.update("UPDATE customers SET role = 'ADMIN' WHERE id = ?", other);
        orders.checkout(customer, cart(line(1, 1)));
        mvc.perform(post("/api/admin/categories").with(login("bob")).with(csrf()).contentType("application/json")
                        .content("{\"name\":\"home & LIVING\"}"))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.detail").value("A category with this name already exists."));
        mvc.perform(delete("/api/admin/categories/1").with(login("bob")).with(csrf()))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.detail").value("This category still has products. Move or delete them first."));
        mvc.perform(delete("/api/admin/products/1").with(login("bob")).with(csrf()))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.detail").value(
                        "This product has been ordered and cannot be deleted. Set its stock to 0 instead."));
        String product = """
                {"name":"Synthetic","description":"Synthetic product","price":"1.00","stock":1,
                 "imagePath":"/assets/mug.svg","categoryId":999999}""";
        mvc.perform(post("/api/admin/products").with(login("bob")).with(csrf()).contentType("application/json")
                        .content(product))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.detail").value("Category not found."));
        mvc.perform(post("/api/admin/products").with(login("bob")).with(csrf()).contentType("application/json")
                        .content(product.replace("/assets/mug.svg", "/assets/../index.html")))
                .andExpect(status().isBadRequest());
    }

    @Test
    void realSessionCsrfTokenCanBeUsedAndMissingTokenIsDenied() throws Exception {
        var result = mvc.perform(get("/api/auth/csrf").with(login("alice"))).andExpect(status().isOk()).andReturn();
        var session = (MockHttpSession) result.getRequest().getSession(false);
        var token = json.readTree(result.getResponse().getContentAsString());
        String body = "{\"displayName\":\"Alice\",\"recipient\":\"Example\",\"address\":\"Example Road\"}";
        mvc.perform(put("/api/account").session(session).with(login("alice"))
                .header(token.get("headerName").asString(), token.get("token").asString())
                .contentType("application/json").content(body)).andExpect(status().isOk());
        mvc.perform(put("/api/account").session(session).with(login("alice")).contentType("application/json")
                .content(body)).andExpect(status().isForbidden());
        mvc.perform(get("/api/auth/me").with(login("bob")))
                .andExpect(jsonPath("$.customer.displayName").value("Test customer"));
    }

    @Test
    void cancellationRestoresStockOnceAndShippingIsFinal() throws Exception {
        long id = orders.checkout(customer, cart(line(1, 2))).id();
        race(() -> orders.cancelByCustomer(customer, id), () -> orders.cancelByCustomer(customer, id));
        orders.cancelByCustomer(customer, id);
        assertThat(stock(1)).isEqualTo(18);
        assertThatThrownBy(() -> orders.changeStatusByAdmin(id, OrderStatus.SHIPPED))
                .isInstanceOf(ConflictException.class);

        long shipped = orders.checkout(customer, cart(line(1, 1))).id();
        orders.changeStatusByAdmin(shipped, OrderStatus.SHIPPED);
        assertThatThrownBy(() -> orders.cancelByCustomer(customer, shipped)).isInstanceOf(ConflictException.class);
        assertThat(stock(1)).isEqualTo(17);
    }

    @Test
    void simultaneousCustomersCannotOversell() throws Exception {
        db.update("UPDATE products SET stock = 1 WHERE id = 1");
        var results = race(() -> attempt(customer), () -> attempt(other));
        assertThat(results).containsExactlyInAnyOrder(true, false);
        assertThat(stock(1)).isZero();
        assertThat(count("shop_orders")).isEqualTo(1);
    }

    @Test
    void simultaneousRetriesCreateOneOrder() throws Exception {
        var cart = cart(line(1, 2));
        var results = race(() -> orders.checkout(customer, cart).id(), () -> orders.checkout(customer, cart).id());
        assertThat(results.getFirst()).isEqualTo(results.getLast());
        assertThat(stock(1)).isEqualTo(16);
        assertThat(count("shop_orders")).isEqualTo(1);
    }

    @Test
    void googleSignInStartsWithTheConfiguredCallback() throws Exception {
        var redirect = mvc.perform(get("/oauth2/authorization/google")).andExpect(status().is3xxRedirection())
                .andReturn().getResponse().getRedirectedUrl();
        assertThat(redirect).startsWith("https://accounts.google.com/")
                .contains("client_id=synthetic-client-id")
                .contains("redirect_uri=http://127.0.0.1:3000/login/oauth2/code/google")
                .contains("scope=openid%20profile%20email")
                .contains("state=");
        mvc.perform(get("/api/auth/me")).andExpect(jsonPath("$.loginAvailable").value(true));
    }

    @Test
    void issuerAndSubjectDefineIdentityAndEmailDoesNotGrantAdmin() {
        accounts.register("https://accounts.google.com", "new-subject", "alice@example.invalid", null);
        accounts.register("https://accounts.google.com", "new-subject", "alice@example.invalid", null);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM customers WHERE subject = 'new-subject'", Integer.class))
                .isEqualTo(1);
        assertThat(db.queryForObject("SELECT role FROM customers WHERE subject = 'new-subject'", String.class))
                .isEqualTo("CUSTOMER");
    }

    private void resetData() {
        db.update("DELETE FROM order_lines");
        db.update("DELETE FROM shop_orders");
        db.update("DELETE FROM customers");
        db.update("UPDATE products SET name = 'Harbour ceramic mug', stock = 18, price = 24.90 WHERE id = 1");
        db.update("UPDATE products SET stock = 7 WHERE id = 2");
    }

    private long customer(String subject) {
        db.update("""
                INSERT INTO customers (issuer, subject, email, display_name)
                VALUES ('https://accounts.google.com', ?, ?, 'Test customer')""",
                subject, subject + "@example.invalid");
        return db.queryForObject("SELECT id FROM customers WHERE subject = ?", Long.class, subject);
    }

    private static OidcLoginRequestPostProcessor login(String subject) {
        return oidcLogin().idToken(token -> token.claim("iss", "https://accounts.google.com").subject(subject));
    }

    private static CheckoutLineRequest line(long productId, int quantity) {
        return new CheckoutLineRequest(productId, quantity);
    }

    private static CheckoutRequest cart(String key, CheckoutLineRequest... lines) {
        return new CheckoutRequest(key, "Synthetic Recipient", "123 Example Road, Test City", List.of(lines));
    }

    private static CheckoutRequest cart(CheckoutLineRequest... lines) {
        return cart(UUID.randomUUID().toString(), lines);
    }

    private int stock(long id) {
        return db.queryForObject("SELECT stock FROM products WHERE id = ?", Integer.class, id);
    }

    private int count(String table) {
        return db.queryForObject("SELECT COUNT(*) FROM " + table, Integer.class);
    }

    private boolean attempt(long customerId) {
        try {
            orders.checkout(customerId, cart(line(1, 1)));
            return true;
        } catch (ConflictException expected) {
            return false;
        }
    }

    private static <T> List<T> race(Callable<T> one, Callable<T> two) throws Exception {
        try (var pool = Executors.newFixedThreadPool(2)) {
            var gate = new CountDownLatch(1);
            var first = pool.submit(() -> { gate.await(); return one.call(); });
            var second = pool.submit(() -> { gate.await(); return two.call(); });
            gate.countDown();
            return List.of(first.get(15, TimeUnit.SECONDS), second.get(15, TimeUnit.SECONDS));
        }
    }
}
