import React, { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { apiRequest } from "../config/api";
import { useTheme } from "../context/ThemeContext";
import { WorkspaceEnv, WorkspaceWindow } from "../types/models";

export const WorkspaceScreen: React.FC = () => {
  const { palette } = useTheme();
  const [windows, setWindows] = useState<WorkspaceWindow[]>([]);
  const [env, setEnv] = useState<WorkspaceEnv>("obsidian");
  const [title, setTitle] = useState("");

  const load = async () => {
    try {
      const res = await apiRequest<{ environment: WorkspaceEnv; windows: WorkspaceWindow[] }>("/api/mobile/workspace/");
      setEnv(res.environment || "obsidian");
      setWindows(res.windows || []);
    } catch {}
  };

  useEffect(() => { load(); }, []);

  const addWindow = async () => {
    if (!title.trim()) return;
    await apiRequest("/api/mobile/workspace/", {
      method: "POST",
      body: JSON.stringify({ title: title.trim(), content: "", window_type: "note" }),
    });
    setTitle("");
    load();
  };

  const saveContent = async (id: number, content: string) => {
    await apiRequest(`/api/mobile/workspace/${id}/`, {
      method: "PATCH",
      body: JSON.stringify({ content }),
    });
  };

  const remove = async (id: number) => {
    await apiRequest(`/api/mobile/workspace/${id}/`, { method: "DELETE" });
    setWindows((prev) => prev.filter((w) => w.id !== id));
  };

  const envBg = env === "gallery" ? "#e4e4e7" : env === "horizon" ? "#111319" : "#060608";

  return (
    <ScrollView style={{ flex: 1, backgroundColor: envBg }} contentContainerStyle={styles.content}>
      <Text style={[styles.heading, { color: env === "gallery" ? "#1d1d1f" : "#ffffff" }]}>Spatial Workspace</Text>
      <Text style={{ color: env === "gallery" ? "#515154" : "#a1a1aa", fontSize: 13 }}>
        Floating windows synced live with OPTIVA desktop OS.
      </Text>

      <View style={styles.envRow}>
        {(["obsidian", "gallery", "horizon"] as WorkspaceEnv[]).map((e) => (
          <TouchableOpacity
            key={e}
            onPress={() => setEnv(e)}
            style={[
              styles.envPill,
              {
                borderColor: env === e ? palette.accent : "rgba(128,128,128,0.35)",
                backgroundColor: env === e ? palette.pillBg : "transparent",
              },
            ]}
          >
            <Text style={{ color: env === "gallery" ? "#1d1d1f" : "#fff", fontSize: 12, textTransform: "capitalize" }}>
              {e}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      <View style={styles.addRow}>
        <TextInput
          placeholder="New spatial window title..."
          placeholderTextColor="#71717a"
          value={title}
          onChangeText={setTitle}
          style={[styles.input, { color: env === "gallery" ? "#1d1d1f" : "#fff" }]}
        />
        <TouchableOpacity onPress={addWindow} style={[styles.btn, { backgroundColor: env === "gallery" ? "#1d1d1f" : "#fff" }]}>
          <Text style={{ color: env === "gallery" ? "#fff" : "#000", fontWeight: "600", fontSize: 13 }}>Add</Text>
        </TouchableOpacity>
      </View>

      {windows.map((w) => (
        <View
          key={w.id}
          style={[
            styles.windowCard,
            {
              backgroundColor: env === "gallery" ? "rgba(255,255,255,0.88)" : "rgba(24,24,28,0.86)",
              borderColor: env === "gallery" ? "rgba(0,0,0,0.1)" : "rgba(255,255,255,0.14)",
            },
          ]}
        >
          <View style={styles.winHead}>
            <Text style={{ color: env === "gallery" ? "#1d1d1f" : "#fff", fontWeight: "600", fontSize: 14 }}>
              {w.title}
            </Text>
            <TouchableOpacity onPress={() => remove(w.id)}>
              <Text style={{ color: "#71717a", fontSize: 12 }}>Close</Text>
            </TouchableOpacity>
          </View>
          <TextInput
            multiline
            defaultValue={w.content}
            onEndEditing={(e) => saveContent(w.id, e.nativeEvent.text)}
            placeholder="Tap to edit — saves to OPTIVA Cloud..."
            placeholderTextColor="#71717a"
            style={[styles.winText, { color: env === "gallery" ? "#1d1d1f" : "#e4e4e7" }]}
          />
        </View>
      ))}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  content: { padding: 20, gap: 14, paddingBottom: 40 },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  envRow: { flexDirection: "row", gap: 8, marginTop: 4 },
  envPill: { paddingVertical: 6, paddingHorizontal: 14, borderRadius: 999, borderWidth: 1 },
  addRow: { flexDirection: "row", gap: 8, alignItems: "center" },
  input: { flex: 1, borderWidth: 1, borderColor: "rgba(128,128,128,0.35)", borderRadius: 12, paddingHorizontal: 12, paddingVertical: 10 },
  btn: { paddingVertical: 10, paddingHorizontal: 18, borderRadius: 999 },
  windowCard: { borderRadius: 20, borderWidth: 1, padding: 16 },
  winHead: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 10 },
  winText: { minHeight: 72, textAlignVertical: "top", fontSize: 13, lineHeight: 20 },
});
