package nz.webshop.catalogue;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import java.util.concurrent.*;
import nz.webshop.shop.*;
import static nz.webshop.shop.ShopDtos.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.security.oauth2.core.oidc.*;
import org.springframework.security.oauth2.core.oidc.user.DefaultOidcUser;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.OidcLoginRequestPostProcessor;
import org.springframework.web.server.ResponseStatusException;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@Tag("mysql")
@SpringBootTest
@AutoConfigureMockMvc
class ShopMySqlTest {
 @Autowired JdbcTemplate db;
 @Autowired Orders orders;
 @Autowired Accounts accounts;
 @Autowired MockMvc mvc;
 @Autowired ObjectMapper json;
 long customer, other;
 @DynamicPropertySource static void database(DynamicPropertyRegistry registry) {
  if(Boolean.getBoolean("webshop.test.isolatedMysql")) {
   var mysql=IsolatedMySql.start();
   registry.add("spring.datasource.url",mysql::url);registry.add("spring.datasource.username",()->"webshop_test");registry.add("spring.datasource.password",mysql::password);
  } else {
   registry.add("spring.datasource.url",()->System.getenv("WEBSHOP_TEST_DB_URL"));registry.add("spring.datasource.username",()->System.getenv("WEBSHOP_TEST_DB_USERNAME"));registry.add("spring.datasource.password",()->System.getenv("WEBSHOP_TEST_DB_PASSWORD"));
  }
  registry.add("spring.flyway.locations",()->"classpath:db/migration,classpath:db/local");
 }
 @BeforeEach void setup() {
  db.update("DELETE FROM order_lines");db.update("DELETE FROM shop_orders");db.update("DELETE FROM customers");
  db.update("UPDATE products SET name='Harbour ceramic mug',stock=18,price=24.90 WHERE id=1");db.update("UPDATE products SET stock=7 WHERE id=2");db.update("UPDATE products SET stock=0 WHERE id=5");
  customer=customer("alice");other=customer("bob");
 }
 @AfterEach void cleanup() {
  db.update("DELETE FROM order_lines");db.update("DELETE FROM shop_orders");db.update("DELETE FROM customers");
  db.update("UPDATE products SET name='Harbour ceramic mug',stock=18,price=24.90 WHERE id=1");
  db.update("UPDATE products SET stock=7 WHERE id=2");
  db.update("DELETE FROM products WHERE category_id IN (SELECT id FROM categories WHERE name='Synthetic new category')");
  db.update("DELETE FROM categories WHERE name='Synthetic new category'");
 }
 long customer(String subject) {
  db.update("INSERT INTO customers(issuer,subject,email,display_name) VALUES ('https://accounts.google.com',?,?,'Test customer')",subject,subject+"@example.invalid");
  return db.queryForObject("SELECT id FROM customers WHERE subject=?",Long.class,subject);
 }
 OidcLoginRequestPostProcessor login(String subject) { return oidcLogin().idToken(t->t.claim("iss","https://accounts.google.com").subject(subject)); }
 Checkout cart(String key,Line... lines) { return new Checkout(key,"Synthetic Recipient","123 Example Road, Test City",List.of(lines)); }
 Checkout cart(Line... lines) { return cart(UUID.randomUUID().toString(),lines); }
 int stock(long id) { return db.queryForObject("SELECT stock FROM products WHERE id=?",Integer.class,id); }
 long id(Map<String,Object> order) { return ((Number)order.get("id")).longValue(); }
 @Test void totalsSnapshotsAndRetryAreExact() {
  var cart=cart(new Line(1L,3),new Line(2L,1));var placed=orders.checkout(customer,cart);
  assertThat(placed.get("total")).isEqualTo("153.70");assertThat(stock(1)).isEqualTo(15);
  db.update("UPDATE products SET price=99.99 WHERE id=1");
  assertThat(orders.checkout(customer,cart).get("id")).isEqualTo(placed.get("id"));assertThat(stock(1)).isEqualTo(15);
  assertThat(orders.detail(id(placed),customer,false).get("total")).isEqualTo("153.70");
  assertThatThrownBy(()->orders.checkout(customer,cart(cart.requestKey(),new Line(1L,2)))).isInstanceOf(ResponseStatusException.class).hasMessageContaining("different order");
 }
 @Test void aFailedLineRollsBackTheWholeOrderAndStock() {
  assertThatThrownBy(()->orders.checkout(customer,cart(new Line(1L,2),new Line(5L,1)))).isInstanceOf(ResponseStatusException.class);
  assertThat(stock(1)).isEqualTo(18);assertThat(db.queryForObject("SELECT COUNT(*) FROM shop_orders",Integer.class)).isZero();
  assertThatThrownBy(()->orders.checkout(customer,cart(new Line(1L,1),new Line(1L,1)))).isInstanceOf(ResponseStatusException.class);
 }
 @Test void aDatabaseFailureAfterTheFirstStockDeductionRollsBackAllWrites() {
  db.execute("CREATE TRIGGER fail_synthetic_order_line BEFORE INSERT ON order_lines FOR EACH ROW BEGIN IF NEW.product_id=2 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Synthetic checkout failure'; END IF; END");
  try {
   assertThatThrownBy(()->orders.checkout(customer,cart(new Line(1L,2),new Line(2L,1)))).isInstanceOf(org.springframework.dao.DataAccessException.class);
   assertThat(stock(1)).isEqualTo(18);assertThat(stock(2)).isEqualTo(7);
   assertThat(db.queryForObject("SELECT COUNT(*) FROM shop_orders",Integer.class)).isZero();
   assertThat(db.queryForObject("SELECT COUNT(*) FROM order_lines",Integer.class)).isZero();
  } finally { db.execute("DROP TRIGGER fail_synthetic_order_line"); }
 }
 @Test void ownershipCsrfAndAdministratorBoundaries() throws Exception {
  long id=id(orders.checkout(customer,cart(new Line(1L,1))));
  mvc.perform(get("/api/orders/"+id).with(login("bob"))).andExpect(status().isNotFound());
  mvc.perform(post("/api/orders/"+id+"/cancel").with(login("bob")).with(csrf())).andExpect(status().isNotFound());
  mvc.perform(get("/api/admin/products").with(login("alice"))).andExpect(status().isForbidden());
  mvc.perform(put("/api/account").with(login("alice")).contentType("application/json").content("{}" )).andExpect(status().isForbidden());
  mvc.perform(post("/api/orders").with(login("alice")).with(csrf()).contentType("application/json").content(json.writeValueAsString(cart(new Line(1L,0))))).andExpect(status().isBadRequest());
  db.update("UPDATE customers SET role='ADMIN' WHERE id=?",customer);
  mvc.perform(get("/api/admin/orders/"+id).with(login("alice"))).andExpect(status().isOk());
  mvc.perform(get("/api/admin/products").with(login("alice"))).andExpect(status().isOk());
  mvc.perform(get("/api/auth/me").with(login("alice"))).andExpect(jsonPath("$.customer.role").value("ADMIN"));
 }
 @Test void catalogueToOrderAndAdminManagement() throws Exception {
  mvc.perform(get("/api/products/1")).andExpect(status().isOk());
  var result=mvc.perform(post("/api/orders").with(login("alice")).with(csrf()).contentType("application/json").content(json.writeValueAsString(cart(new Line(1L,2))))).andExpect(status().isOk()).andExpect(jsonPath("$.total").value("49.80")).andReturn();
  long orderId=json.readTree(result.getResponse().getContentAsString()).get("id").asLong();
  mvc.perform(get("/api/orders").with(login("alice"))).andExpect(jsonPath("$[0].id").value(orderId));
  db.update("UPDATE customers SET role='ADMIN' WHERE id=?",other);
  String product="{\"name\":\"Edited mug\",\"description\":\"Synthetic product\",\"price\":\"30.00\",\"stock\":18,\"expectedStock\":18,\"imagePath\":\"/assets/mug.svg\",\"categoryId\":1}";
  mvc.perform(put("/api/admin/products/1").with(login("bob")).with(csrf()).contentType("application/json").content(product)).andExpect(status().isConflict());
  mvc.perform(put("/api/admin/products/1").with(login("bob")).with(csrf()).contentType("application/json").content(product.replace("\"expectedStock\":18","\"expectedStock\":16"))).andExpect(status().isOk());
  mvc.perform(get("/api/orders/"+orderId).with(login("alice"))).andExpect(jsonPath("$.lines[0].unitPrice").value("24.90")).andExpect(jsonPath("$.lines[0].name").value("Harbour ceramic mug"));
  mvc.perform(delete("/api/admin/products/1").with(login("bob")).with(csrf())).andExpect(status().isConflict());
  mvc.perform(post("/api/admin/categories").with(login("bob")).with(csrf()).contentType("application/json").content("{\"name\":\"Synthetic new category\"}")).andExpect(status().isOk());
  long category=db.queryForObject("SELECT id FROM categories WHERE name='Synthetic new category'",Long.class);
  mvc.perform(post("/api/admin/products").with(login("bob")).with(csrf()).contentType("application/json").content(product.replace("\"categoryId\":1","\"categoryId\":"+category))).andExpect(status().isOk());
  long newProduct=db.queryForObject("SELECT id FROM products WHERE category_id=?",Long.class,category);
  mvc.perform(delete("/api/admin/products/"+newProduct).with(login("bob")).with(csrf())).andExpect(status().isOk());
  mvc.perform(delete("/api/admin/categories/"+category).with(login("bob")).with(csrf())).andExpect(status().isOk());
  mvc.perform(put("/api/admin/orders/"+orderId+"/status").with(login("bob")).with(csrf()).contentType("application/json").content("{\"status\":\"SHIPPED\"}")).andExpect(jsonPath("$.status").value("SHIPPED"));
  db.update("UPDATE products SET name='Harbour ceramic mug' WHERE id=1");
 }
 @Test void realSessionCsrfTokenCanBeUsedAndMissingTokenIsDenied() throws Exception {
  var result=mvc.perform(get("/api/auth/csrf").with(login("alice"))).andExpect(status().isOk()).andReturn();
  var session=(org.springframework.mock.web.MockHttpSession)result.getRequest().getSession(false);
  var token=json.readTree(result.getResponse().getContentAsString());
  String body="{\"displayName\":\"Alice\",\"recipient\":\"Example\",\"address\":\"Example Road\"}";
  mvc.perform(put("/api/account").session(session).with(login("alice")).header(token.get("headerName").asText(),token.get("token").asText()).contentType("application/json").content(body)).andExpect(status().isOk());
  mvc.perform(put("/api/account").session(session).with(login("alice")).contentType("application/json").content(body)).andExpect(status().isForbidden());
  mvc.perform(get("/api/auth/me").with(login("bob"))).andExpect(jsonPath("$.customer.displayName").value("Test customer"));
 }
 @Test void cancellationRestoresStockOnceAndShippingIsFinal() throws Exception {
  long id=id(orders.checkout(customer,cart(new Line(1L,2))));
  race(()->orders.transition(id,customer,false,"CANCELLED"),()->orders.transition(id,customer,false,"CANCELLED"));
  orders.transition(id,customer,false,"CANCELLED");assertThat(stock(1)).isEqualTo(18);
  assertThatThrownBy(()->orders.transition(id,customer,true,"SHIPPED")).isInstanceOf(ResponseStatusException.class);
  long shipped=id(orders.checkout(customer,cart(new Line(1L,1))));orders.transition(shipped,customer,true,"SHIPPED");
  assertThatThrownBy(()->orders.transition(shipped,customer,false,"CANCELLED")).isInstanceOf(ResponseStatusException.class);assertThat(stock(1)).isEqualTo(17);
 }
 @Test void simultaneousCustomersCannotOversell() throws Exception {
  db.update("UPDATE products SET stock=1 WHERE id=1");
  var results=race(()->attempt(customer),()->attempt(other));
  assertThat(results).containsExactlyInAnyOrder(true,false);assertThat(stock(1)).isZero();
  assertThat(db.queryForObject("SELECT COUNT(*) FROM shop_orders",Integer.class)).isEqualTo(1);
 }
 boolean attempt(long customer) { try { orders.checkout(customer,cart(new Line(1L,1)));return true; } catch(ResponseStatusException expected) { assertThat(expected.getStatusCode().value()).isEqualTo(409);return false; } }
 @Test void simultaneousRetriesCreateOneOrder() throws Exception {
  var cart=cart(new Line(1L,2));
  var results=race(()->id(orders.checkout(customer,cart)),()->id(orders.checkout(customer,cart)));
  assertThat(results.getFirst()).isEqualTo(results.getLast());assertThat(stock(1)).isEqualTo(16);
  assertThat(db.queryForObject("SELECT COUNT(*) FROM shop_orders",Integer.class)).isEqualTo(1);
 }
 <T> List<T> race(Callable<T> one,Callable<T> two) throws Exception {
  try(var pool=Executors.newFixedThreadPool(2)) {
   var gate=new CountDownLatch(1);var a=pool.submit(()->{gate.await();return one.call();});var b=pool.submit(()->{gate.await();return two.call();});gate.countDown();
   return List.of(a.get(15,TimeUnit.SECONDS),b.get(15,TimeUnit.SECONDS));
  }
 }
 @Test void issuerAndSubjectDefineIdentityAndEmailDoesNotGrantAdmin() {
  var token=OidcIdToken.withTokenValue("synthetic").issuer("https://accounts.google.com").subject("new-subject").claim("email","alice@example.invalid").claim("email_verified",true).build();
  var user=new DefaultOidcUser(List.of(new SimpleGrantedAuthority("ROLE_USER")),token);
  accounts.register(user);accounts.register(user);
  assertThat(db.queryForObject("SELECT COUNT(*) FROM customers WHERE subject='new-subject'",Integer.class)).isEqualTo(1);
  assertThat(db.queryForObject("SELECT role FROM customers WHERE subject='new-subject'",String.class)).isEqualTo("CUSTOMER");
 }
}
