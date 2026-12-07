package nz.webshop.controller;

import java.util.List;
import nz.webshop.config.SecurityConfig;
import nz.webshop.dto.CategoryResponse;
import nz.webshop.service.CategoryService;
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

@WebMvcTest(controllers = CategoryController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import(SecurityConfig.class)
class CategoryControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean CategoryService categories;

    @Test
    void anonymousCustomersCanListCategories() throws Exception {
        when(categories.categories()).thenReturn(List.of(new CategoryResponse(1L, "Home & living")));
        mvc.perform(get("/api/categories")).andExpect(status().isOk())
                .andExpect(jsonPath("$[0].name").value("Home & living"));
    }

    @Test
    void categoriesCannotBeChangedThroughThePublicEndpoint() throws Exception {
        mvc.perform(post("/api/categories").with(csrf())).andExpect(status().isUnauthorized());
        verifyNoInteractions(categories);
    }
}
