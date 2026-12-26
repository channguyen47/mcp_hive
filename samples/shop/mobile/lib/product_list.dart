import 'package:flutter/material.dart';

import 'product.dart';

class ProductList extends StatelessWidget {
  const ProductList({super.key, required this.products});

  final Future<List<Product>> products;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Products')),
      body: FutureBuilder<List<Product>>(
        future: products,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}'));
          }
          if (!snapshot.hasData) {
            return const Center(child: CircularProgressIndicator());
          }
          return ListView(
            children: [
              for (final product in snapshot.data!)
                ListTile(
                  title: Text(product.name),
                  subtitle: Text(product.soldOut ? 'Sold out' : '${product.price.toStringAsFixed(0)} ₫'),
                ),
            ],
          );
        },
      ),
    );
  }
}
