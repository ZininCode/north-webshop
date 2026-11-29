-- Local/test profile only. Synthetic products, no reference-project data.
-- Existing rows are preserved if this repeatable seed later changes.
INSERT INTO categories (id, name) VALUES (1, 'Home & living'), (2, 'Outdoors'), (3, 'Everyday essentials')
ON DUPLICATE KEY UPDATE id = categories.id;

-- Clothing category IDs are allocated normally to avoid colliding with admin-created categories.
INSERT INTO categories (name) VALUES ('Tops'), ('Knitwear'), ('Bottoms'), ('Dresses'), ('Outerwear')
ON DUPLICATE KEY UPDATE id = categories.id;

INSERT INTO products (id, name, description, price, currency, stock, image_path, category_id) VALUES
(1, 'Harbour ceramic mug', 'A generous ceramic mug with a deep blue glaze. Made for slow mornings and a good cup of tea. Holds 350 ml; dishwasher safe.', 24.90, 'NZD', 18, '/assets/mug.svg', 1),
(2, 'Coastal daypack', 'A lightweight 18-litre daypack for the daily commute or a coastal walk. Includes a padded back, adjustable straps and two bottle pockets.', 79.00, 'NZD', 7, '/assets/daypack.svg', 2),
(3, 'Market tote', 'A sturdy cotton canvas tote for market finds and everyday errands. Wide handles and a flat base make it comfortable to carry.', 19.50, 'NZD', 32, '/assets/tote.svg', 3),
(4, 'Ridge insulated bottle', 'A reusable 750 ml stainless steel bottle with a screw-top lid. Double-wall insulation keeps your drink ready for the next adventure.', 34.95, 'NZD', 12, '/assets/bottle.svg', 2),
(5, 'Fern linen cushion', 'A soft, fern-green linen cushion cover with a concealed zip. Measures 45 x 45 cm. Cover only; gentle cold wash.', 42.00, 'NZD', 0, '/assets/cushion.svg', 1),
(6, 'Pocket notebook set', 'Three pocket notebooks with plain, lined and dotted pages. Recycled paper and a simple stitched binding for everyday ideas.', 12.90, 'NZD', 25, '/assets/notebooks.svg', 3),
(7, 'Willow cotton T-shirt', 'A sage-green crew-neck T-shirt with a relaxed cut, short sleeves and soft cotton jersey. An easy everyday layer. Synthetic sample: one standard size.', 29.90, 'NZD', 24, '/assets/product-photos/cotton-tee.png', (SELECT id FROM categories WHERE name = 'Tops')),
(8, 'Sunday linen shirt', 'An off-white linen shirt with a button front, long sleeves and an airy relaxed fit. Natural fabric texture with a clean everyday finish. Synthetic sample: one standard size.', 69.00, 'NZD', 16, '/assets/product-photos/linen-shirt.png', (SELECT id FROM categories WHERE name = 'Tops')),
(9, 'Hearth ribbed jumper', 'An oatmeal crew-neck jumper with ribbed knit texture, long sleeves and comfortable dropped shoulders. A soft layer for cooler days. Synthetic sample: one standard size.', 89.90, 'NZD', 12, '/assets/product-photos/ribbed-jumper.png', (SELECT id FROM categories WHERE name = 'Knitwear')),
(10, 'City zip hoodie', 'A charcoal-grey cotton hoodie with a full-length zip, drawstring hood and front pockets. A comfortable casual layer. Synthetic sample: one standard size.', 74.90, 'NZD', 20, '/assets/product-photos/zip-hoodie.png', (SELECT id FROM categories WHERE name = 'Tops')),
(11, 'Dune wide-leg trousers', 'Sand-beige tailored trousers with a high waist and a fluid wide-leg silhouette. An easy choice for smart casual outfits. Synthetic sample: one standard size.', 79.90, 'NZD', 14, '/assets/product-photos/wide-leg-trousers.png', (SELECT id FROM categories WHERE name = 'Bottoms')),
(12, 'Everyday straight jeans', 'Mid-blue denim jeans with a classic straight leg, belt loops and five-pocket styling. A versatile everyday wardrobe staple. Synthetic sample: one standard size.', 84.90, 'NZD', 18, '/assets/product-photos/straight-jeans.png', (SELECT id FROM categories WHERE name = 'Bottoms')),
(13, 'Clay wrap midi dress', 'A terracotta wrap-style midi dress with short sleeves, a V-neck and a tie waist. A relaxed silhouette with a softly draped skirt. Synthetic sample: one standard size.', 109.00, 'NZD', 10, '/assets/product-photos/midi-dress.png', (SELECT id FROM categories WHERE name = 'Dresses')),
(14, 'Indigo denim jacket', 'A dark-indigo trucker jacket with a button front, chest pockets and structured denim seams. A classic outer layer. Synthetic sample: one standard size.', 119.00, 'NZD', 11, '/assets/product-photos/denim-jacket.png', (SELECT id FROM categories WHERE name = 'Outerwear'))
ON DUPLICATE KEY UPDATE id = products.id;
