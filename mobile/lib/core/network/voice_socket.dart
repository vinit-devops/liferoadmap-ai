import 'dart:async';
import 'dart:convert';

import 'package:web_socket_channel/web_socket_channel.dart';

class VoiceSocketEvent {
  VoiceSocketEvent({required this.event, this.text, this.audioUrl, this.message});

  final String event;
  final String? text;
  final String? audioUrl;
  final String? message;

  factory VoiceSocketEvent.fromJson(Map<String, dynamic> json) {
    return VoiceSocketEvent(
      event: json['event'] as String,
      text: json['text'] as String?,
      audioUrl: json['audio_url'] as String?,
      message: json['message'] as String?,
    );
  }
}

class VoiceSocketClient {
  VoiceSocketClient(this._channel);

  final WebSocketChannel _channel;
  final _eventsController = StreamController<VoiceSocketEvent>.broadcast();

  Stream<VoiceSocketEvent> get events => _eventsController.stream;

  static VoiceSocketClient connect({
    required String baseWsUrl,
    required String conversationId,
    required String token,
  }) {
    final url = Uri.parse('$baseWsUrl/ws/voice/$conversationId?token=$token');
    final channel = WebSocketChannel.connect(url);
    final client = VoiceSocketClient(channel);
    channel.stream.listen((dynamic message) {
      if (message is String) {
        final decoded = jsonDecode(message) as Map<String, dynamic>;
        client._eventsController.add(VoiceSocketEvent.fromJson(decoded));
      }
    }, onError: (Object error) {
      client._eventsController.add(VoiceSocketEvent(event: 'error', message: error.toString()));
    });
    return client;
  }

  void sendAudioChunk(List<int> bytes, {bool endOfTurn = false}) {
    _channel.sink.add(
      jsonEncode({
        'event': 'user_audio_stream',
        'audio_chunk': base64Encode(bytes),
        'end_of_turn': endOfTurn,
      }),
    );
  }

  Future<void> close() async {
    await _channel.sink.close();
    await _eventsController.close();
  }
}
