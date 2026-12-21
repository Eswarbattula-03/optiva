import * as Haptics from "expo-haptics";
import React, { useEffect, useState } from "react";
import {
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { apiRequest } from "../config/api";
import { useTheme } from "../context/ThemeContext";
import { OptivaDevice } from "../types/models";

export const DevicesScreen: React.FC = () => {
  const { palette } = useTheme();
  const [devices, setDevices] = useState<OptivaDevice[]>([]);
  const [newName, setNewName] = useState("");

  const load = async () => {
    try {
      const res = await apiRequest<{ devices: OptivaDevice[] }>("/api/mobile/devices/");
      setDevices(res.devices || []);
    } catch {}
  };

  useEffect(() => { load(); }, []);

  const pairDevice = async () => {
    if (!newName.trim()) return;
    await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    await apiRequest("/api/mobile/devices/", {
      method: "POST",
      body: JSON.stringify({ name: newName.trim(), device_type: "headset" }),
    });
    setNewName("");
    load();
  };

  const toggleDevice = async (id: number) => {
    await Haptics.selectionAsync();
    await apiRequest(`/api/mobile/devices/${id}/`, {
      method: "POST",
      body: JSON.stringify({ action: "toggle" }),
    });
    load();
  };

  const removeDevice = (id: number, name: string) => {
    Alert.alert("Unpair Device", `Remove ${name}?`, [
      { text: "Cancel", style: "cancel" },
      {
        text: "Unpair",
        style: "destructive",
        onPress: async () => {
          await apiRequest(`/api/mobile/devices/${id}/`, { method: "DELETE" });
          load();
        },
      },
    ]);
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: palette.bg }} contentContainerStyle={styles.content}>
      <Text style={[styles.heading, { color: palette.text }]}>Vision Devices</Text>
      <Text style={[styles.sub, { color: palette.textSecondary }]}>Pair, monitor battery, and manage OPTIVA connectivity.</Text>

      <View style={[styles.pairRow, { backgroundColor: palette.surface, borderColor: palette.border }]}>
        <TextInput
          placeholder="New device name..."
          placeholderTextColor={palette.textMuted}
          value={newName}
          onChangeText={setNewName}
          style={{ flex: 1, color: palette.text, paddingHorizontal: 10 }}
        />
        <TouchableOpacity onPress={pairDevice} style={[styles.btn, { backgroundColor: palette.buttonBg }]}>
          <Text style={{ color: palette.buttonText, fontWeight: "600", fontSize: 13 }}>Pair</Text>
        </TouchableOpacity>
      </View>

      {devices.map((d) => (
        <View key={d.id} style={[styles.card, { backgroundColor: palette.surface, borderColor: palette.border }]}>
          <View style={styles.rowBetween}>
            <Text style={{ color: palette.text, fontSize: 16, fontWeight: "600" }}>{d.name}</Text>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <View
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: 4,
                  backgroundColor: d.status === "connected" ? palette.success : palette.warning,
                }}
              />
              <Text style={{ color: palette.textSecondary, fontSize: 12 }}>{d.status}</Text>
            </View>
          </View>
          <Text style={{ color: palette.textMuted, fontSize: 12, marginTop: 4 }}>
            {d.device_type_label} · {d.serial_number} · v{d.firmware_version}
          </Text>
          <View style={{ flexDirection: "row", gap: 16, marginVertical: 14 }}>
            <Text style={{ color: palette.textSecondary, fontSize: 13 }}>Battery: {d.battery_level}%</Text>
            <Text style={{ color: palette.textSecondary, fontSize: 13 }}>Wi-Fi 7: {d.signal_strength}%</Text>
          </View>
          <View style={{ flexDirection: "row", gap: 10 }}>
            <TouchableOpacity onPress={() => toggleDevice(d.id)} style={[styles.btn, { backgroundColor: palette.buttonBg }]}>
              <Text style={{ color: palette.buttonText, fontSize: 12, fontWeight: "600" }}>
                {d.status === "connected" ? "Standby" : "Connect"}
              </Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={() => removeDevice(d.id, d.name)} style={[styles.ghostBtn, { borderColor: palette.border }]}>
              <Text style={{ color: palette.textSecondary, fontSize: 12 }}>Unpair</Text>
            </TouchableOpacity>
          </View>
        </View>
      ))}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  content: { padding: 20, gap: 12, paddingBottom: 40 },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  sub: { fontSize: 13, marginBottom: 8 },
  pairRow: { flexDirection: "row", alignItems: "center", borderRadius: 16, borderWidth: 1, padding: 8, marginBottom: 6 },
  card: { borderRadius: 20, borderWidth: 1, padding: 18 },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  btn: { paddingVertical: 9, paddingHorizontal: 18, borderRadius: 999 },
  ghostBtn: { paddingVertical: 9, paddingHorizontal: 16, borderRadius: 999, borderWidth: 1 },
});
