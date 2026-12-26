class Product {
  const Product({required this.name, required this.price, required this.stock});

  final String name;
  final double price;
  final int stock;

  bool get soldOut => stock == 0;
}
