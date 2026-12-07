package nz.webshop.shop;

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

@WebMvcTest(controllers = AdminController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import(SecurityConfig.class)
class ShopControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean AccountService accounts;
    @MockitoBean AdminService admin;

    OidcLoginRequestPostProcessor alice() {
        return oidcLogin().idToken(t -> t.claim("iss", "https://accounts.google.com").subject("alice"));
    }

    @Test
    void ordinaryGoogleCustomerCannotUseAdminEndpointsEvenWithAnAdminAuthority() throws Exception {
        mvc.perform(get("/api/admin/products").with(alice().authorities(new SimpleGrantedAuthority("ROLE_ADMIN"))))
                .andExpect(status().isForbidden());
        mvc.perform(post("/api/admin/categories").with(alice()).with(csrf()).contentType("application/json")
                .content("{\"name\":\"Example\"}")).andExpect(status().isForbidden());
        verifyNoInteractions(admin);
    }
}
