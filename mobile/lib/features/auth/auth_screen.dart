import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lifemap_ai/shared/providers/auth_provider.dart';

class AuthScreen extends ConsumerStatefulWidget {
  const AuthScreen({super.key});

  @override
  ConsumerState<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends ConsumerState<AuthScreen> {
  final _phoneController = TextEditingController();
  final _otpController = TextEditingController();
  String? _verificationId;
  bool _busy = false;

  @override
  void dispose() {
    _phoneController.dispose();
    _otpController.dispose();
    super.dispose();
  }

  Future<void> _googleSignIn() async {
    setState(() => _busy = true);
    try {
      await ref.read(authActionsProvider).signInWithGoogle();
      if (mounted) {
        context.go('/conversation');
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  Future<void> _sendOtp() async {
    setState(() => _busy = true);
    try {
      await ref.read(authActionsProvider).startPhoneOtp(
            phoneNumber: _phoneController.text.trim(),
            onCodeSent: (verificationId) {
              setState(() => _verificationId = verificationId);
            },
          );
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  Future<void> _verifyOtp() async {
    final verificationId = _verificationId;
    if (verificationId == null) {
      return;
    }
    setState(() => _busy = true);
    try {
      await ref.read(authActionsProvider).verifyOtp(
            verificationId: verificationId,
            smsCode: _otpController.text.trim(),
          );
      if (mounted) {
        context.go('/conversation');
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Sign in')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: _busy ? null : _googleSignIn,
                icon: const Icon(Icons.account_circle),
                label: const Text('Continue with Google'),
              ),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _phoneController,
              decoration: const InputDecoration(labelText: 'Phone number with country code'),
            ),
            const SizedBox(height: 8),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton(
                onPressed: _busy ? null : _sendOtp,
                child: const Text('Send OTP'),
              ),
            ),
            if (_verificationId != null) ...[
              const SizedBox(height: 12),
              TextField(
                controller: _otpController,
                decoration: const InputDecoration(labelText: 'OTP code'),
              ),
              const SizedBox(height: 8),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: _busy ? null : _verifyOtp,
                  child: const Text('Verify OTP'),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
