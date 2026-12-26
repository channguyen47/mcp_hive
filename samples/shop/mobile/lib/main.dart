import 'package:flutter/material.dart';

import 'product.dart';
import 'product_list.dart';

void main() {
  runApp(
    MaterialApp(
      title: 'Shop',
      home: ProductList(
        products: Future.value(const [
          Product(name: 'Silk', price: 450000, stock: 3),
          Product(name: 'Scarf', price: 180000, stock: 0),
        ]),
      ),
    ),
  );
}
