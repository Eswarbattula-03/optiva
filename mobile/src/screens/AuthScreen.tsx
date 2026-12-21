import * as Haptics from "expo-haptics";
import React, { useState } from "react";
import {
  ActivityIndicator,
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { getApiBaseUrl, resetApiBaseUrl, setApiBaseUrl, testBackendConnection } from "../config/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

export const AuthScreen: React.FC = () => {
  const { palette } = useTheme();
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async () => {
    setSubmitting(true);
    try {
      await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
      if (mode === "login") {
        await login(username.trim(), password);
      } else {
        await register({
          username: username.trim(),
          email: email.trim(),
          password,
          first_name: firstName.trim(),
          last_name: lastName.trim(),
        });
      }
    } catch (err: any) {
      Alert.alert("OPTIVA", err?.message || "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleServerPrompt = async () => {
    const check = await testBackendConnection();
    Alert.alert(
      check.ok ? "Backend Connected" : "Connection Check",
      `${check.message}\n\nURL:\n${check.url}\n\nNote: Cloudflare Quick Tunnel URLs change every time cloudflared restarts.`,
      [
        { text: "Use .env URL", onPress: async () => { await resetApiBaseUrl(); } },
        { text: "OK", style: "cancel" },
      ]
    );
  };

  return (
    <KeyboardAvoidingView
      style={[styles.root, { backgroundColor: palette.bg }]}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <View style={styles.header}>
          <Text style={[styles.brand, { color: palette.text }]}>OPTIVA</Text>
          <Text style={[styles.tagline, { color: palette.textMuted }]}>EXPERIENCE BEYOND REALITY.</Text>
        </View>

        <View style={[styles.card, { backgroundColor: palette.surface, borderColor: palette.border }]}>
          <Text style={[styles.title, { color: palette.text }]}>
            {mode === "login" ? "Sign in" : "Create OPTIVA ID"}
          </Text>
          <Text style={[styles.subtitle, { color: palette.textSecondary }]}>
            {mode === "login"
              ? "Access your Vision devices, workspace, and cloud vault."
              : "Unified identity across OPTIVA hardware, web, and mobile."}
          </Text>

          {mode === "register" && (
            <View style={{ flexDirection: "row", gap: 10 }}>
              <TextInput
                placeholder="First name"
                placeholderTextColor={palette.textMuted}
                value={firstName}
                onChangeText={setFirstName}
                style={[styles.input, { flex: 1, color: palette.text, borderColor: palette.border }]}
              />
              <TextInput
                placeholder="Last name"
                placeholderTextColor={palette.textMuted}
                value={lastName}
                onChangeText={setLastName}
                style={[styles.input, { flex: 1, color: palette.text, borderColor: palette.border }]}
              />
            </View>
          )}

          <TextInput
            placeholder={mode === "login" ? "Username or email" : "Username"}
            placeholderTextColor={palette.textMuted}
            autoCapitalize="none"
            value={username}
            onChangeText={setUsername}
            style={[styles.input, { color: palette.text, borderColor: palette.border }]}
          />

          {mode === "register" && (
            <TextInput
              placeholder="Email address"
              placeholderTextColor={palette.textMuted}
              autoCapitalize="none"
              keyboardType="email-address"
              value={email}
              onChangeText={setEmail}
              style={[styles.input, { color: palette.text, borderColor: palette.border }]}
            />
          )}

          <TextInput
            placeholder="Password"
            placeholderTextColor={palette.textMuted}
            secureTextEntry
            value={password}
            onChangeText={setPassword}
            style={[styles.input, { color: palette.text, borderColor: palette.border }]}
          />

          <TouchableOpacity
            onPress={handleSubmit}
            disabled={submitting}
            style={[styles.btn, { backgroundColor: palette.buttonBg }]}
          >
            {submitting ? (
              <ActivityIndicator color={palette.buttonText} />
            ) : (
              <Text style={[styles.btnText, { color: palette.buttonText }]}>
                {mode === "login" ? "Continue" : "Create Account"}
              </Text>
            )}
          </TouchableOpacity>

          <TouchableOpacity
            onPress={() => setMode(mode === "login" ? "register" : "login")}
            style={styles.switchBtn}
          >
            <Text style={{ color: palette.textSecondary, fontSize: 13 }}>
              {mode === "login" ? "New to OPTIVA? Create an ID" : "Already have an ID? Sign in"}
            </Text>
          </TouchableOpacity>
        </View>

        <TouchableOpacity onPress={handleServerPrompt} style={{ marginTop: 22 }}>
          <Text style={{ color: palette.textMuted, fontSize: 11 }}>Demo: aarav / OptivaUser@2026 · Tap for API info</Text>
        </TouchableOpacity>
      </ScrollView>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  root: { flex: 1 },
  scroll: { flexGrow: 1, justifyContent: "center", alignItems: "center", padding: 24 },
  header: { alignItems: "center", marginBottom: 34 },
  brand: { fontSize: 22, fontWeight: "600", letterSpacing: 10, marginBottom: 6 },
  tagline: { fontSize: 9, letterSpacing: 3.5 },
  card: { width: "100%", borderRadius: 24, borderWidth: 1, padding: 24, gap: 12 },
  title: { fontSize: 24, fontWeight: "600", letterSpacing: -0.5 },
  subtitle: { fontSize: 13, lineHeight: 19, marginBottom: 8 },
  input: {
    borderWidth: 1,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 13,
    fontSize: 14,
  },
  btn: { borderRadius: 999, paddingVertical: 14, alignItems: "center", marginTop: 6 },
  btnText: { fontWeight: "600", fontSize: 14 },
  switchBtn: { alignItems: "center", paddingTop: 6 },
});
