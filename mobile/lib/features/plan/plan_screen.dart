import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lifemap_ai/shared/providers/conversation_provider.dart';
import 'package:lifemap_ai/shared/providers/plan_provider.dart';

class PlanScreen extends ConsumerWidget {
  const PlanScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final conversationId = ref.watch(conversationControllerProvider).conversationId;
    if (conversationId == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Roadmap')),
        body: const Center(child: Text('Start a conversation first.')),
      );
    }
    final planAsync = ref.watch(planProvider(conversationId));
    return Scaffold(
      appBar: AppBar(
        title: const Text('Roadmap'),
        actions: [
          IconButton(
            onPressed: () => context.go('/reassessment'),
            icon: const Icon(Icons.calendar_month),
          ),
        ],
      ),
      body: planAsync.when(
        data: (plan) {
          final content = (plan['content'] as Map<String, dynamic>? ?? <String, dynamic>{});
          final phases = (content['phases'] as List<dynamic>? ?? <dynamic>[]);
          final schedule = (content['daily_schedule'] as List<dynamic>? ?? <dynamic>[]);
          final flags = (content['flags'] as List<dynamic>? ?? <dynamic>[]);
          final deferred = (content['deferred_items'] as List<dynamic>? ?? <dynamic>[]);
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(content['honest_assessment']?.toString() ?? 'No assessment', style: Theme.of(context).textTheme.bodyLarge),
              const SizedBox(height: 12),
              _section('Flags', flags),
              _section('Daily Schedule', schedule),
              _section('Phases', phases),
              _section('Deferred Items', deferred),
              _section('Revenue Projection', [content['revenue_projection'] ?? {}]),
            ],
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('Failed to load plan: $error')),
      ),
    );
  }

  Widget _section(String title, List<dynamic> items) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            for (final item in items) Text('- ${item.toString()}'),
          ],
        ),
      ),
    );
  }
}
