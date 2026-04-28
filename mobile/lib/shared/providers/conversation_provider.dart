import 'dart:async';
import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:just_audio/just_audio.dart';
import 'package:lifemap_ai/core/network/api_client.dart';
import 'package:lifemap_ai/core/network/voice_socket.dart';
import 'package:lifemap_ai/shared/providers/auth_provider.dart';
import 'package:record/record.dart';

class ConversationViewState {
  ConversationViewState({
    this.conversationId,
    this.partialTranscript = '',
    this.assistantText = '',
    this.isRecording = false,
    this.error,
  });

  final String? conversationId;
  final String partialTranscript;
  final String assistantText;
  final bool isRecording;
  final String? error;

  ConversationViewState copyWith({
    String? conversationId,
    String? partialTranscript,
    String? assistantText,
    bool? isRecording,
    String? error,
  }) {
    return ConversationViewState(
      conversationId: conversationId ?? this.conversationId,
      partialTranscript: partialTranscript ?? this.partialTranscript,
      assistantText: assistantText ?? this.assistantText,
      isRecording: isRecording ?? this.isRecording,
      error: error,
    );
  }
}

final conversationControllerProvider =
    StateNotifierProvider<ConversationController, ConversationViewState>(
  (ref) => ConversationController(ref),
);

class ConversationController extends StateNotifier<ConversationViewState> {
  ConversationController(this._ref) : super(ConversationViewState());

  final Ref _ref;
  final AudioRecorder _recorder = AudioRecorder();
  final AudioPlayer _player = AudioPlayer();
  VoiceSocketClient? _socket;
  StreamSubscription<FileSystemEvent>? _recordSubscription;

  Future<void> initConversation() async {
    final api = _ref.read(apiClientProvider);
    final response = await api.post('/conversations');
    final data = response.data as Map<String, dynamic>;
    state = state.copyWith(
      conversationId: data['id'] as String,
      assistantText: data['first_question'] as String,
    );
    final audioUrl = data['audio_url'] as String?;
    if (audioUrl != null) {
      await _player.setUrl(audioUrl);
      await _player.play();
    }
  }

  Future<void> startRecording() async {
    if (state.conversationId == null) {
      await initConversation();
    }
    final token = await _ref.read(idTokenProvider.future);
    if (token == null) {
      state = state.copyWith(error: 'Not authenticated');
      return;
    }
    _socket ??= VoiceSocketClient.connect(
      baseWsUrl: const String.fromEnvironment('WS_BASE_URL', defaultValue: 'ws://10.0.2.2:8000'),
      conversationId: state.conversationId!,
      token: token,
    );
    _socket!.events.listen(_onVoiceEvent);

    const config = RecordConfig(encoder: AudioEncoder.pcm16bits, sampleRate: 16000, numChannels: 1);
    final path = '/tmp/lifemap_audio_${DateTime.now().millisecondsSinceEpoch}.pcm';
    await _recorder.start(config, path: path);
    state = state.copyWith(isRecording: true);
    _recordSubscription = File(path).parent.watch(events: FileSystemEvent.modify).listen((_) async {
      final bytes = await File(path).readAsBytes();
      if (bytes.isNotEmpty) {
        _socket?.sendAudioChunk(bytes);
      }
    });
  }

  Future<void> stopRecording() async {
    final path = await _recorder.stop();
    await _recordSubscription?.cancel();
    if (path != null) {
      final bytes = await File(path).readAsBytes();
      if (bytes.isNotEmpty) {
        _socket?.sendAudioChunk(bytes, endOfTurn: true);
      }
    }
    state = state.copyWith(isRecording: false);
  }

  Future<void> sendTextFallback(String text) async {
    final api = _ref.read(apiClientProvider);
    final response = await api.post('/conversations/${state.conversationId}/turns', data: {'text': text});
    final data = response.data as Map<String, dynamic>;
    state = state.copyWith(assistantText: data['text'] as String, partialTranscript: '');
    final audioUrl = data['audio_url'] as String?;
    if (audioUrl != null) {
      await _player.setUrl(audioUrl);
      await _player.play();
    }
  }

  Future<void> disposeConversation() async {
    await _socket?.close();
    await _recorder.dispose();
    await _player.dispose();
    await _recordSubscription?.cancel();
  }

  Future<void> _onVoiceEvent(VoiceSocketEvent event) async {
    if (event.event == 'transcript_partial') {
      state = state.copyWith(partialTranscript: event.text ?? '');
      return;
    }
    if (event.event == 'ai_response') {
      state = state.copyWith(assistantText: event.text ?? state.assistantText);
      if (event.audioUrl != null) {
        await _player.setUrl(event.audioUrl!);
        await _player.play();
      }
      return;
    }
    if (event.event == 'error') {
      state = state.copyWith(error: event.message ?? 'Voice pipeline error');
    }
  }
}
