package nz.webshop.service;

import java.util.List;
import nz.webshop.dto.CategoryResponse;
import nz.webshop.repository.CategoryRepository;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class CategoryService {
    private final CategoryRepository categories;

    public CategoryService(CategoryRepository categories) {
        this.categories = categories;
    }

    public List<CategoryResponse> categories() {
        return categories.findAll(Sort.by("name")).stream().map(CategoryResponse::from).toList();
    }
}
