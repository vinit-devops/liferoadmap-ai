import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lifemap_ai/shared/providers/conversation_provider.dart';

class ConversationScreen extends ConsumerStatefulWidget {
  const ConversationScreen({super.key});

  @override
  ConsumerState<ConversationScreen> createState() => _ConversationScreenState();
}

class _ConversationScreenState extends ConsumerState<ConversationScreen> {
  final _textController = TextEditingController();

  @override
  void dispose() {
    _textController.dispose();
    ref.read(conversationControllerProvider.notifier).disposeConversation();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(conversationControllerProvider);
    final controller = ref.read(conversationControllerProvider.notifier);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Voice Intake'),
        actions: [
          IconButton(
            onPressed: () => context.go('/plan'),
            icon: const Icon(Icons.map_outlined),
          ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Assistant', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text(state.assistantText.isEmpty ? 'Tap mic to begin' : state.assistantText),
              ),
            ),
            const SizedBox(height: 12),
            Text('Transcript', style: Theme.of(context).textTheme.titleMedium),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text(state.partialTranscript),
              ),
            ),
            const SizedBox(height: 16),
            Container(
              height: 18,
              decoration: BoxDecoration(
                color: state.isRecording ? Colors.redAccent : Colors.grey.shade400,
                borderRadius: BorderRadius.circular(9),
              ),
            )
                .animate(onPlay: (controller) => controller.repeat())
                .scaleX(begin: 0.2, end: 1.0, duration: 500.ms, curve: Curves.easeInOut),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: FilledButton.icon(
                    onPressed: state.isRecording ? controller.stopRecording : controller.startRecording,
                    icon: Icon(state.isRecording ? Icons.stop_circle : Icons.mic),
                    label: Text(state.isRecording ? 'Stop' : 'Record'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),
            TextField(
              controller: _textController,
              decoration: const InputDecoration(
                labelText: 'Voice failed? Type your response',
                border: OutlineInputBorder(),
              ),
              minLines: 2,
              maxLines: 3,
            ),
            const SizedBox(height: 8),
            FilledButton(
              onPressed: () async {
                if (_textController.text.trim().isEmpty) {
                  return;
                }
                await controller.sendTextFallback(_textController.text.trim());
                _textController.clear();
              },
              child: const Text('Send Text'),
            ),
            if (state.error != null) ...[
              const SizedBox(height: 8),
              Text(
                state.error!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
