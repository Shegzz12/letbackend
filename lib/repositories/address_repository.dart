import 'package:hive_flutter/hive_flutter.dart';
import '../models/shipping_model.dart';
import '../services/hive_service.dart';
import '../models/address.dart';

class AddressRepository {
  Future<List<Address>> getAddresses() async {
    final List<Address> addresses = [
      Address(
        id: '1',
        label: 'Home',
        fullAddress: '123 Main Street, Apt 48',
        city: 'New York',
        state: 'NY',
        zipCode: '10001',
        isDefault: true,
        type: AddressType.home,
      ),
      Address(
        id: '2',
        label: 'Work',
        fullAddress: '599 Shallom Street, Apt 58',
        city: 'Dallas',
        state: 'Texas',
        zipCode: '10001',
        isDefault: false,
        type: AddressType.other,
      ),
      Address(
        id: '3',
        label: 'Office',
        fullAddress: '324 Business Ave, Suite 200',
        city: 'New York',
        state: 'NY',
        zipCode: '10002',
        isDefault: false,
        type: AddressType.office,
      ),
    ];

    try {
      final shippingBox = HiveService.shippingAddress;
      final savedAddress = shippingBox.get('userShippingAddress') as ShippingAddress?;

      if (savedAddress != null && !savedAddress.isEmpty) {
        final hiveAddress = Address.fromShippingAddress(
          savedAddress,
          id: 'hive_address',
          label: 'My Saved Address',
          isDefault: false,
          type: AddressType.home,
        );
        
        addresses.add(hiveAddress);
      }
    } catch (e) {
      print('Error loading saved address: $e');
    }

    return addresses;
  }

  Future<Address?> getDefaultAddress() async {
    final addresses = await getAddresses();
    try {
      return addresses.firstWhere((address) => address.isDefault);
    } catch (e) {
      return addresses.isNotEmpty ? addresses.first : null;
    }
  }

  Future<void> saveAddressToHive(Address address) async {
    try {
      final shippingBox = HiveService.shippingAddress;
      final shippingAddress = address.toShippingAddress();
      await shippingBox.put('userShippingAddress', shippingAddress);
    } catch (e) {
      print('Error saving address to Hive: $e');
      rethrow;
    }
  }

  Future<void> updateAddress(String id, Address updatedAddress) async {
    if (id == 'hive_address') {
      await saveAddressToHive(updatedAddress);
    }
    // For other addresses, you might want to implement persistence logic
  }

  Future<void> deleteAddress(String id) async {
    if (id == 'hive_address') {
      try {
        final shippingBox = HiveService.shippingAddress;
        await shippingBox.delete('userShippingAddress');
      } catch (e) {
        print('Error deleting address from Hive: $e');
        rethrow;
      }
    }
    // For other addresses, you might want to implement deletion logic
  }
}
