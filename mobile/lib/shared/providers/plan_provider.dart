import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:lifemap_ai/core/network/api_client.dart';

final planProvider = FutureProvider.family<Map<String, dynamic>, String>((ref, conversationId) async {
  final api = ref.read(apiClientProvider);
  final response = await api.get('/plans/$conversationId');
  return response.data as Map<String, dynamic>;
});
