package nz.webshop.controller;

import nz.webshop.config.SecurityConfig;
import nz.webshop.exception.ApiExceptionHandler;
import nz.webshop.service.AccountService;
import nz.webshop.service.AdminService;
import nz.webshop.service.OrderService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = AdminController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import({SecurityConfig.class, ApiExceptionHandler.class})
class AdminControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean(name = "accountService") AccountService accounts;
    @MockitoBean AdminService admin;
    @MockitoBean OrderService orders;

    @Test
    void ordinaryGoogleCustomerCannotUseAdminEndpointsEvenWithAnAdminAuthority() throws Exception {
        mvc.perform(get("/api/admin/products")
                        .with(TestLogins.alice().authorities(new SimpleGrantedAuthority("ROLE_ADMIN"))))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.detail").value("Administrator access required."));
        mvc.perform(post("/api/admin/categories").with(TestLogins.alice()).with(csrf())
                .contentType("application/json").content("{\"name\":\"Example\"}")).andExpect(status().isForbidden());
        verifyNoInteractions(admin, orders);
    }

    @Test
    void administratorRoleFromTheDatabaseGrantsAccess() throws Exception {
        when(accounts.isAdmin("https://accounts.google.com", "alice")).thenReturn(true);
        mvc.perform(get("/api/admin/products").with(TestLogins.alice())).andExpect(status().isOk());
        mvc.perform(put("/api/admin/orders/1/status").with(TestLogins.alice()).with(csrf())
                .contentType("application/json").content("{\"status\":\"PLACED\"}")).andExpect(status().isBadRequest());
        verify(admin).products(0);
        verifyNoInteractions(orders);
    }
}
