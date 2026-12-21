import * as DocumentPicker from "expo-document-picker";
import React, { useEffect, useState } from "react";
import { Alert, ScrollView, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { apiRequest } from "../config/api";
import { useTheme } from "../context/ThemeContext";
import { CloudFile } from "../types/models";

export const CloudScreen: React.FC = () => {
  const { palette } = useTheme();
  const [files, setFiles] = useState<CloudFile[]>([]);
  const [usedMB, setUsedMB] = useState(0);

  const load = async () => {
    try {
      const res = await apiRequest<{ used_mb: number; files: CloudFile[] }>("/api/mobile/cloud/");
      setFiles(res.files || []);
      setUsedMB(res.used_mb || 0);
    } catch {}
  };

  useEffect(() => { load(); }, []);

  const upload = async () => {
    try {
      const res = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true });
      if (res.canceled || !res.assets?.[0]) return;
      const asset = res.assets[0];
      const form = new FormData();
      form.append("title", asset.name);
      form.append("folder", "Documents");
      form.append("file", {
        uri: asset.uri,
        name: asset.name,
        type: asset.mimeType || "application/octet-stream",
      } as any);
      await apiRequest("/api/mobile/cloud/", { method: "POST", body: form });
      load();
    } catch (e: any) {
      Alert.alert("Upload Failed", e?.message || "Could not upload file.");
    }
  };

  const remove = async (id: number) => {
    await apiRequest(`/api/mobile/cloud/${id}/`, { method: "DELETE" });
    load();
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: palette.bg }} contentContainerStyle={styles.content}>
      <View style={styles.topRow}>
        <View>
          <Text style={[styles.heading, { color: palette.text }]}>Cloud Vault</Text>
          <Text style={{ color: palette.textSecondary, fontSize: 12 }}>{usedMB} MB used of 5 GB</Text>
        </View>
        <TouchableOpacity onPress={upload} style={[styles.btn, { backgroundColor: palette.buttonBg }]}>
          <Text style={{ color: palette.buttonText, fontWeight: "600", fontSize: 13 }}>Upload</Text>
        </TouchableOpacity>
      </View>

      {files.map((f) => (
        <View key={f.id} style={[styles.row, { backgroundColor: palette.surface, borderColor: palette.border }]}>
          <View style={{ flex: 1 }}>
            <Text style={{ color: palette.text, fontWeight: "500", fontSize: 14 }}>{f.title}</Text>
            <Text style={{ color: palette.textMuted, fontSize: 12 }}>
              {f.folder} · {f.file_ext} · {f.human_size}
            </Text>
          </View>
          <TouchableOpacity onPress={() => remove(f.id)}>
            <Text style={{ color: palette.danger, fontSize: 12 }}>Delete</Text>
          </TouchableOpacity>
        </View>
      ))}
      {files.length === 0 && (
        <Text style={{ color: palette.textMuted, textAlign: "center", marginTop: 40 }}>No files uploaded yet.</Text>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  content: { padding: 20, gap: 12, paddingBottom: 40 },
  topRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 6 },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  btn: { borderRadius: 999, paddingHorizontal: 18, paddingVertical: 9 },
  row: { borderRadius: 16, borderWidth: 1, padding: 16, flexDirection: "row", alignItems: "center" },
});
