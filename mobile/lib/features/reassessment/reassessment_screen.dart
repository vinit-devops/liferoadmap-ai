import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:lifemap_ai/core/network/api_client.dart';
import 'package:lifemap_ai/shared/providers/conversation_provider.dart';
import 'package:lifemap_ai/shared/providers/plan_provider.dart';

class ReassessmentScreen extends ConsumerStatefulWidget {
  const ReassessmentScreen({super.key});

  @override
  ConsumerState<ReassessmentScreen> createState() => _ReassessmentScreenState();
}

class _ReassessmentScreenState extends ConsumerState<ReassessmentScreen> {
  final _controller = TextEditingController();
  String? _result;
  bool _loading = false;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final conversationId = ref.read(conversationControllerProvider).conversationId;
    if (conversationId == null) {
      setState(() => _result = 'Start a conversation and generate a plan first.');
      return;
    }
    setState(() => _loading = true);
    try {
      final plan = await ref.read(planProvider(conversationId).future);
      final planId = plan['id'] as String;
      final api = ref.read(apiClientProvider);
      final response = await api.post('/reviews/$planId', data: {'checkin': _controller.text.trim()});
      final data = response.data as Map<String, dynamic>;
      setState(() => _result = data['summary']?.toString() ?? 'Review generated');
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Monthly Reassessment')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(
              controller: _controller,
              decoration: const InputDecoration(
                labelText: 'What changed this month?',
                border: OutlineInputBorder(),
              ),
              minLines: 4,
              maxLines: 6,
            ),
            const SizedBox(height: 10),
            FilledButton(
              onPressed: _loading ? null : _submit,
              child: Text(_loading ? 'Submitting...' : 'Submit review'),
            ),
            if (_result != null) ...[
              const SizedBox(height: 12),
              Text(_result!),
            ],
          ],
        ),
      ),
    );
  }
}
