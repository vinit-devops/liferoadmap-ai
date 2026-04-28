import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_sign_in/google_sign_in.dart';

final firebaseAuthProvider = Provider<FirebaseAuth>((ref) => FirebaseAuth.instance);

final authStateProvider = StreamProvider<User?>((ref) {
  return ref.watch(firebaseAuthProvider).authStateChanges();
});

final idTokenProvider = FutureProvider<String?>((ref) async {
  return ref.watch(firebaseAuthProvider).currentUser?.getIdToken();
});

final authActionsProvider = Provider<AuthActions>((ref) {
  return AuthActions(ref.watch(firebaseAuthProvider));
});

class AuthActions {
  AuthActions(this._auth);

  final FirebaseAuth _auth;

  Future<void> signInWithGoogle() async {
    final account = await GoogleSignIn().signIn();
    if (account == null) {
      return;
    }
    final authentication = await account.authentication;
    final credential = GoogleAuthProvider.credential(
      idToken: authentication.idToken,
      accessToken: authentication.accessToken,
    );
    await _auth.signInWithCredential(credential);
  }

  Future<void> startPhoneOtp({
    required String phoneNumber,
    required void Function(String verificationId) onCodeSent,
  }) async {
    await _auth.verifyPhoneNumber(
      phoneNumber: phoneNumber,
      verificationCompleted: (credential) async => _auth.signInWithCredential(credential),
      verificationFailed: (exception) => throw exception,
      codeSent: (verificationId, _) => onCodeSent(verificationId),
      codeAutoRetrievalTimeout: (_) {},
    );
  }

  Future<void> verifyOtp({
    required String verificationId,
    required String smsCode,
  }) async {
    final credential = PhoneAuthProvider.credential(
      verificationId: verificationId,
      smsCode: smsCode,
    );
    await _auth.signInWithCredential(credential);
  }

  Future<void> signOut() => _auth.signOut();
}
