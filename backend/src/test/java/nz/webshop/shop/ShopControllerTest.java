package nz.webshop.shop;

import java.util.Map;
import nz.webshop.config.SecurityConfig;
import nz.webshop.service.AccountService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.OidcLoginRequestPostProcessor;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = {ShopController.class, AdminController.class}, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import(SecurityConfig.class)
class ShopControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean AccountService accounts;
    @MockitoBean Orders orders;
    @MockitoBean AdminService admin;

    OidcLoginRequestPostProcessor alice() {
        return oidcLogin().idToken(t -> t.claim("iss", "https://accounts.google.com").subject("alice"));
    }

    @Test
    void ordersRequireSignIn() throws Exception {
        mvc.perform(get("/api/orders")).andExpect(status().isForbidden());
        verifyNoInteractions(orders);
    }

    @Test
    void ordinaryGoogleCustomerCannotUseAdminEndpointsEvenWithAnAdminAuthority() throws Exception {
        mvc.perform(get("/api/admin/products").with(alice().authorities(new SimpleGrantedAuthority("ROLE_ADMIN"))))
                .andExpect(status().isForbidden());
        mvc.perform(post("/api/admin/categories").with(alice()).with(csrf()).contentType("application/json")
                .content("{\"name\":\"Example\"}")).andExpect(status().isForbidden());
        verifyNoInteractions(admin);
    }

    @Test
    void checkoutUsesServerIdentityInsteadOfSubmittedCustomerId() throws Exception {
        when(accounts.customerId("https://accounts.google.com", "alice")).thenReturn(7L);
        when(orders.checkout(eq(7L), any())).thenReturn(Map.of("id", 1L));
        mvc.perform(post("/api/orders").with(alice()).with(csrf()).contentType("application/json").content("{\"customerId\":999,\"requestKey\":\"11111111-1111-1111-1111-111111111111\",\"recipient\":\"Example\",\"address\":\"Test Road\",\"lines\":[{\"productId\":1,\"quantity\":2}]}")).andExpect(status().isOk());
        verify(orders).checkout(eq(7L), any());
    }

    @Test
    void invalidQuantitiesAndMissingCsrfNeverReachCheckout() throws Exception {
        String body = "{\"requestKey\":\"11111111-1111-1111-1111-111111111111\",\"recipient\":\"Example\",\"address\":\"Test Road\",\"lines\":[{\"productId\":1,\"quantity\":0}]}";
        mvc.perform(post("/api/orders").with(alice()).contentType("application/json").content(body)).andExpect(status().isForbidden());
        mvc.perform(post("/api/orders").with(alice()).with(csrf()).contentType("application/json").content(body)).andExpect(status().isBadRequest());
        mvc.perform(post("/api/orders").with(alice()).with(csrf()).contentType("application/json").content(body.replace("{\"productId\":1,\"quantity\":0}", "null"))).andExpect(status().isBadRequest());
        verifyNoInteractions(orders);
    }
}
