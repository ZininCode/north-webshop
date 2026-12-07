package nz.webshop.controller;

import nz.webshop.config.SecurityConfig;
import nz.webshop.dto.ProfileRequest;
import nz.webshop.exception.ApiExceptionHandler;
import nz.webshop.service.AccountService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = AccountController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import({SecurityConfig.class, ApiExceptionHandler.class})
class AccountControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean AccountService accounts;

    @Test
    void profileUsesTheSignedInIdentityInsteadOfSubmittedIds() throws Exception {
        when(accounts.customerId("https://accounts.google.com", "alice")).thenReturn(7L);
        mvc.perform(put("/api/account").with(TestLogins.alice()).with(csrf()).contentType("application/json")
                        .content("""
                                {"customerId":999,"role":"ADMIN","displayName":"Alice",
                                 "recipient":"Example","address":"Test Road"}"""))
                .andExpect(status().isOk());
        verify(accounts).updateProfile(7L, new ProfileRequest("Alice", "Example", "Test Road"));
    }

    @Test
    void profileChangesNeedSignInAndCsrf() throws Exception {
        String body = "{\"displayName\":\"Alice\",\"recipient\":\"Example\",\"address\":\"Test Road\"}";
        mvc.perform(put("/api/account").with(csrf()).contentType("application/json").content(body))
                .andExpect(status().isUnauthorized());
        mvc.perform(put("/api/account").with(TestLogins.alice()).contentType("application/json").content(body))
                .andExpect(status().isForbidden());
        verify(accounts, never()).updateProfile(anyLong(), any());
    }
}
