import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:lifemap_ai/features/auth/auth_screen.dart';
import 'package:lifemap_ai/features/conversation/conversation_screen.dart';
import 'package:lifemap_ai/features/onboarding/onboarding_screen.dart';
import 'package:lifemap_ai/features/plan/plan_screen.dart';
import 'package:lifemap_ai/features/reassessment/reassessment_screen.dart';
import 'package:lifemap_ai/shared/providers/auth_provider.dart';

final _routerProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authStateProvider);
  return GoRouter(
    initialLocation: '/onboarding',
    redirect: (context, state) {
      if (authState.value == null && state.uri.path != '/auth' && state.uri.path != '/onboarding') {
        return '/auth';
      }
      return null;
    },
    routes: [
      GoRoute(path: '/onboarding', builder: (context, state) => const OnboardingScreen()),
      GoRoute(path: '/auth', builder: (context, state) => const AuthScreen()),
      GoRoute(path: '/conversation', builder: (context, state) => const ConversationScreen()),
      GoRoute(path: '/plan', builder: (context, state) => const PlanScreen()),
      GoRoute(path: '/reassessment', builder: (context, state) => const ReassessmentScreen()),
    ],
  );
});

class LifeMapApp extends ConsumerWidget {
  const LifeMapApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(_routerProvider);
    return MaterialApp.router(
      title: 'LifeMap AI',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: Colors.teal,
        brightness: Brightness.light,
        useMaterial3: true,
      ),
      routerConfig: router,
    );
  }
}
