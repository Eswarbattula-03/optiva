import React, { useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { apiRequest } from "../config/api";
import { useTheme } from "../context/ThemeContext";

interface ChatMsg {
  id: string;
  role: "user" | "assistant";
  content: string;
}

export const AssistantScreen: React.FC = () => {
  const { palette } = useTheme();
  const [messages, setMessages] = useState<ChatMsg[]>([
    { id: "init", role: "assistant", content: "Welcome to OPTIVA AI. Ask about devices, comparisons, budgets, or support." },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const send = async (text?: string) => {
    const query = (text ?? input).trim();
    if (!query || sending) return;
    setMessages((prev) => [...prev, { id: String(Date.now()), role: "user", content: query }]);
    setInput("");
    setSending(true);
    try {
      const res = await apiRequest<{ reply: string }>("/api/mobile/assistant/chat/", {
        method: "POST",
        body: JSON.stringify({ message: query }),
      });
      setMessages((prev) => [...prev, { id: String(Date.now() + 1), role: "assistant", content: res.reply }]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { id: String(Date.now() + 1), role: "assistant", content: "Unable to reach OPTIVA AI right now." },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={{ flex: 1, backgroundColor: palette.bg }}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView contentContainerStyle={styles.feed}>
        <Text style={[styles.heading, { color: palette.text }]}>AI Concierge</Text>
        <View style={styles.prompts}>
          {["Best headset under ₹1.5L", "Compare Vision One vs Air", "Shipping & warranty"].map((p) => (
            <TouchableOpacity
              key={p}
              onPress={() => send(p)}
              style={[styles.promptChip, { borderColor: palette.border }]}
            >
              <Text style={{ color: palette.textSecondary, fontSize: 12 }}>{p}</Text>
            </TouchableOpacity>
          ))}
        </View>

        {messages.map((m) => (
          <View
            key={m.id}
            style={[
              styles.bubble,
              m.role === "user"
                ? { alignSelf: "flex-end", backgroundColor: palette.buttonBg }
                : { alignSelf: "flex-start", backgroundColor: palette.surface, borderWidth: 1, borderColor: palette.border },
            ]}
          >
            <Text style={{ color: m.role === "user" ? palette.buttonText : palette.text, fontSize: 14, lineHeight: 20 }}>
              {m.content}
            </Text>
          </View>
        ))}
      </ScrollView>

      <View style={[styles.bar, { borderTopColor: palette.border, backgroundColor: palette.surface }]}>
        <TextInput
          placeholder="Ask OPTIVA AI..."
          placeholderTextColor={palette.textMuted}
          value={input}
          onChangeText={setInput}
          style={[styles.input, { color: palette.text, borderColor: palette.border }]}
        />
        <TouchableOpacity onPress={() => send()} style={[styles.sendBtn, { backgroundColor: palette.buttonBg }]}>
          <Text style={{ color: palette.buttonText, fontWeight: "600", fontSize: 13 }}>Send</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  feed: { padding: 20, gap: 12, paddingBottom: 24 },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  prompts: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginBottom: 8 },
  promptChip: { borderWidth: 1, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 6 },
  bubble: { maxWidth: "82%", borderRadius: 18, paddingHorizontal: 15, paddingVertical: 11 },
  bar: { flexDirection: "row", gap: 8, padding: 12, borderTopWidth: 1, alignItems: "center" },
  input: { flex: 1, borderWidth: 1, borderRadius: 999, paddingHorizontal: 14, paddingVertical: 10 },
  sendBtn: { borderRadius: 999, paddingHorizontal: 18, paddingVertical: 10 },
});
