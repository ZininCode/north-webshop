package nz.webshop.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import nz.webshop.config.SecurityConfig;
import nz.webshop.dto.CustomerResponse;
import nz.webshop.model.Role;
import nz.webshop.service.AccountService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = AuthController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import(SecurityConfig.class)
class AuthControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean AccountService accounts;

    @Test
    void signInStatusIsPublicAndShowsTheSignedInCustomer() throws Exception {
        when(accounts.customer("https://accounts.google.com", "alice"))
                .thenReturn(new CustomerResponse(7L, "alice@example.invalid", "Alice", Role.CUSTOMER, "", ""));
        mvc.perform(get("/api/auth/me")).andExpect(status().isOk())
                .andExpect(jsonPath("$.authenticated").value(false))
                .andExpect(jsonPath("$.customer").doesNotExist());
        mvc.perform(get("/api/auth/me").with(TestLogins.alice()))
                .andExpect(jsonPath("$.authenticated").value(true))
                .andExpect(jsonPath("$.customer.id").value(7));
    }

    @Test
    void sessionCsrfTokenIsRequiredAndLogoutInvalidatesTheSession() throws Exception {
        var result = mvc.perform(get("/api/auth/csrf").with(TestLogins.alice()))
                .andExpect(status().isOk()).andExpect(jsonPath("$.token").isString()).andReturn();
        var session = (MockHttpSession) result.getRequest().getSession(false);
        var token = new ObjectMapper().readTree(result.getResponse().getContentAsString());
        mvc.perform(post("/api/auth/logout").session(session).with(TestLogins.alice()))
                .andExpect(status().isForbidden());
        mvc.perform(post("/api/auth/logout").session(session).with(TestLogins.alice())
                        .header(token.get("headerName").asText(), token.get("token").asText()))
                .andExpect(status().isNoContent());
        assertTrue(session.isInvalid());
    }
}
