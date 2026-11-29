package nz.webshop.catalogue;

import java.util.*;
import nz.webshop.config.SecurityConfig;
import nz.webshop.shop.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;

@WebMvcTest(controllers={ShopController.class,AdminController.class},excludeAutoConfiguration=UserDetailsServiceAutoConfiguration.class)
@Import({SecurityConfig.class,Accounts.class,AdminService.class})
class ShopControllerTest {
 @Autowired MockMvc mvc;
 @MockitoBean JdbcTemplate db;
 @MockitoBean Orders orders;
 @BeforeEach void setup() {
  when(db.queryForList(anyString(),eq("https://accounts.google.com"),eq("alice")))
   .thenReturn(List.of(new HashMap<>(Map.of("id",7L,"role","CUSTOMER","displayName","Alice"))));
 }
 org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.OidcLoginRequestPostProcessor alice() {
  return oidcLogin().idToken(t->t.claim("iss","https://accounts.google.com").subject("alice"));
 }
 @Test void loginIsOptionalForBrowsingButRequiredForPrivateRoutes() throws Exception {
  mvc.perform(get("/api/auth/me")).andExpect(status().isOk()).andExpect(jsonPath("$.authenticated").value(false));
  mvc.perform(get("/api/orders")).andExpect(status().isForbidden());
  mvc.perform(get("/api/auth/me").with(alice())).andExpect(jsonPath("$.customer.id").value(7));
 }
 @Test void ordinaryGoogleCustomerCannotUseAdminEndpointsEvenWithAnAdminAuthority() throws Exception {
  mvc.perform(get("/api/admin/products").with(alice().authorities(new org.springframework.security.core.authority.SimpleGrantedAuthority("ROLE_ADMIN")))).andExpect(status().isForbidden());
  mvc.perform(post("/api/admin/categories").with(alice()).with(csrf()).contentType("application/json").content("{\"name\":\"Example\"}")).andExpect(status().isForbidden());
  verify(db,never()).update(anyString(),any(Object[].class));
 }
 @Test void profileAndCheckoutUseServerIdentityInsteadOfSubmittedCustomerId() throws Exception {
  mvc.perform(put("/api/account").with(alice()).with(csrf()).contentType("application/json").content("{\"customerId\":999,\"role\":\"ADMIN\",\"displayName\":\"Alice\",\"recipient\":\"Example\",\"address\":\"Test Road\"}")).andExpect(status().isOk());
  verify(db).update(anyString(),eq("Alice"),eq("Example"),eq("Test Road"),eq(7L));
  when(orders.checkout(eq(7L),any())).thenReturn(Map.of("id",1L));
  mvc.perform(post("/api/orders").with(alice()).with(csrf()).contentType("application/json").content("{\"customerId\":999,\"requestKey\":\"11111111-1111-1111-1111-111111111111\",\"recipient\":\"Example\",\"address\":\"Test Road\",\"lines\":[{\"productId\":1,\"quantity\":2}]}")).andExpect(status().isOk());
  verify(orders).checkout(eq(7L),any());
 }
 @Test void invalidQuantitiesAndMissingCsrfNeverReachCheckout() throws Exception {
  String body="{\"requestKey\":\"11111111-1111-1111-1111-111111111111\",\"recipient\":\"Example\",\"address\":\"Test Road\",\"lines\":[{\"productId\":1,\"quantity\":0}]}";
  mvc.perform(post("/api/orders").with(alice()).contentType("application/json").content(body)).andExpect(status().isForbidden());
  mvc.perform(post("/api/orders").with(alice()).with(csrf()).contentType("application/json").content(body)).andExpect(status().isBadRequest());
  mvc.perform(post("/api/orders").with(alice()).with(csrf()).contentType("application/json").content(body.replace("{\"productId\":1,\"quantity\":0}","null"))).andExpect(status().isBadRequest());
  verifyNoInteractions(orders);
 }
 @Test void sessionCsrfEndpointProvidesUsableTokenAndLogoutInvalidatesTheSession() throws Exception {
  var result=mvc.perform(get("/api/auth/csrf").with(alice())).andExpect(status().isOk()).andExpect(jsonPath("$.token").isString()).andReturn();
  var session=(org.springframework.mock.web.MockHttpSession)result.getRequest().getSession(false);
  var token=new com.fasterxml.jackson.databind.ObjectMapper().readTree(result.getResponse().getContentAsString());
  mvc.perform(put("/api/account").session(session).with(alice()).header(token.get("headerName").asText(),token.get("token").asText()).contentType("application/json").content("{\"displayName\":\"Alice\",\"recipient\":\"Example\",\"address\":\"Test Road\"}")).andExpect(status().isOk());
  mvc.perform(post("/api/auth/logout").session(session).with(alice()).with(csrf())).andExpect(status().isNoContent());
  Assertions.assertTrue(session.isInvalid());
 }
}
