import 'package:hive/hive.dart';

part 'shipping_model.g.dart';

@HiveType(typeId: 3)
class ShippingAddress extends HiveObject {
  @HiveField(0)
  late String street;

  @HiveField(1)
  late String city;

  @HiveField(2)
  late String zipCode;

  @HiveField(3)
  late String state;

  @HiveField(4)
  late String country;

  @HiveField(5)
  late String imageUrl;

  ShippingAddress({
    this.street = '',
    this.city = '',
    this.zipCode = '',
    this.state = '',
    this.country = '',
    this.imageUrl = '',
  });

  bool get isEmpty => 
    street.isEmpty && 
    city.isEmpty && 
    zipCode.isEmpty && 
    state.isEmpty && 
    country.isEmpty;
}
