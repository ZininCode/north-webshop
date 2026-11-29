package nz.webshop.catalogue;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "categories")
public class Category {
    @Id
    private Long id;
    @Column(nullable = false, unique = true, length = 80)
    private String name;

    protected Category() {}

    public Long getId() { return id; }
    public String getName() { return name; }
}
