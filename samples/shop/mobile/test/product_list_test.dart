import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shop_mobile/product.dart';
import 'package:shop_mobile/product_list.dart';

void main() {
  testWidgets('lists the products and marks those sold out', (tester) async {
    final products = Future.value(const [
      Product(name: 'Silk', price: 450000, stock: 3),
      Product(name: 'Scarf', price: 180000, stock: 0),
    ]);
    await tester.pumpWidget(MaterialApp(home: ProductList(products: products)));
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    await tester.pumpAndSettle();
    expect(find.text('450000 ₫'), findsOneWidget);
    expect(find.text('Sold out'), findsOneWidget);
  });
}
