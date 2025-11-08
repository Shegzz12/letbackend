enum AddressType { home, office, other }

class Address {
  final String id;
  final String label;
  final String fullAddress;
  final String city;
  final String state;
  final String zipCode;
  final bool isDefault;
  final AddressType type;

  Address({
    required this.id,
    required this.label,
    required this.fullAddress,
    required this.city,
    required this.state,
    required this.zipCode,
    this.isDefault = false,
    this.type = AddressType.home,
  });

  factory Address.fromShippingAddress(ShippingAddress shippingAddress, {
    String? id,
    String? label,
    bool isDefault = false,
    AddressType type = AddressType.home,
  }) {
    return Address(
      id: id ?? 'hive_address',
      label: label ?? 'Saved Address',
      fullAddress: '${shippingAddress.street}, ${shippingAddress.city}, ${shippingAddress.state}, ${shippingAddress.country}',
      city: shippingAddress.city,
      state: shippingAddress.state,
      zipCode: shippingAddress.zipCode,
      isDefault: isDefault,
      type: type,
    );
  }

  ShippingAddress toShippingAddress({String? imageUrl}) {
    return ShippingAddress()
      ..street = fullAddress.split(',').first.trim()
      ..city = city
      ..zipCode = zipCode
      ..state = state
      ..country = 'USA' // Default country, you can modify this
      ..imageUrl = imageUrl ?? '';
  }
}
