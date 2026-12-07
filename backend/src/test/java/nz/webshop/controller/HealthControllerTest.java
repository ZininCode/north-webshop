package nz.webshop.controller;

import nz.webshop.config.SecurityConfig;
import nz.webshop.service.HealthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = HealthController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import(SecurityConfig.class)
class HealthControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean HealthService health;

    @Test
    void anonymousHealthyResponseIsMinimalAndNotCached() throws Exception {
        when(health.isReady()).thenReturn(true);
        mvc.perform(get("/api/health")).andExpect(status().isOk())
                .andExpect(content().json("{\"status\":\"UP\"}", true))
                .andExpect(header().string("Cache-Control", "no-store"))
                .andExpect(result -> org.junit.jupiter.api.Assertions.assertNull(result.getRequest().getSession(false)));
    }

    @Test
    void anonymousUnhealthyResponseIsMinimalAndNotCached() throws Exception {
        when(health.isReady()).thenReturn(false);
        mvc.perform(get("/api/health")).andExpect(status().isServiceUnavailable())
                .andExpect(content().json("{\"status\":\"DOWN\"}", true))
                .andExpect(header().string("Cache-Control", "no-store"));
    }

    @Test
    void healthPermissionDoesNotExposeOtherMethodsPathsOrPrivateEndpoints() throws Exception {
        mvc.perform(post("/api/health").with(csrf())).andExpect(status().isForbidden());
        mvc.perform(put("/api/health").with(csrf())).andExpect(status().isForbidden());
        mvc.perform(delete("/api/health").with(csrf())).andExpect(status().isForbidden());
        mvc.perform(head("/api/health")).andExpect(status().isForbidden());
        mvc.perform(get("/api/health/details")).andExpect(status().isForbidden());
        mvc.perform(get("/actuator/health")).andExpect(status().isForbidden());
        mvc.perform(get("/api/orders")).andExpect(status().isForbidden());
        mvc.perform(get("/api/admin/products")).andExpect(status().isForbidden());
        mvc.perform(post("/api/orders").with(oidcLogin())).andExpect(status().isForbidden());
        verifyNoInteractions(health);
    }
}
