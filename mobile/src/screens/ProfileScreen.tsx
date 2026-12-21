import * as Notifications from "expo-notifications";
import React, { useEffect, useState } from "react";
import { Alert, ScrollView, StyleSheet, Switch, Text, TouchableOpacity, View } from "react-native";
import { apiRequest } from "../config/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { OrderSummary } from "../types/models";

export const ProfileScreen: React.FC = () => {
  const { palette, mode, toggleMode } = useTheme();
  const { user, logout, updatePreferences } = useAuth();
  const [orders, setOrders] = useState<OrderSummary[]>([]);

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest<{ orders: OrderSummary[] }>("/api/mobile/orders/");
        setOrders(res.orders || []);
      } catch {}
    })();
  }, []);

  const handleThemeToggle = async () => {
    const next = mode === "dark" ? "light" : "dark";
    toggleMode();
    try { await updatePreferences({ theme: next }); } catch {}
  };

  const handleNotifToggle = async (val: boolean) => {
    if (val) {
      const { status } = await Notifications.requestPermissionsAsync();
      if (status !== "granted") {
        Alert.alert("Notifications", "Enable notification permissions in device settings.");
        return;
      }
    }
    try { await updatePreferences({ notifications_enabled: val }); } catch {}
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: palette.bg }} contentContainerStyle={styles.content}>
      <Text style={[styles.heading, { color: palette.text }]}>Profile</Text>

      <View style={[styles.card, { backgroundColor: palette.surface, borderColor: palette.border }]}>
        <Text style={{ color: palette.text, fontSize: 18, fontWeight: "600" }}>{user?.full_name}</Text>
        <Text style={{ color: palette.textSecondary, fontSize: 13, marginTop: 2 }}>{user?.email}</Text>
      </View>

      <View style={[styles.card, { backgroundColor: palette.surface, borderColor: palette.border, gap: 16 }]}>
        <View style={styles.row}>
          <Text style={{ color: palette.text, fontSize: 14 }}>Light Appearance</Text>
          <Switch value={mode === "light"} onValueChange={handleThemeToggle} />
        </View>
        <View style={styles.row}>
          <Text style={{ color: palette.text, fontSize: 14 }}>Notifications</Text>
          <Switch value={Boolean(user?.notifications_enabled)} onValueChange={handleNotifToggle} />
        </View>
        <View style={styles.row}>
          <Text style={{ color: palette.text, fontSize: 14 }}>Spatial Audio Cues</Text>
          <Switch
            value={Boolean(user?.spatial_audio_enabled)}
            onValueChange={(v) => updatePreferences({ spatial_audio_enabled: v }).catch(() => {})}
          />
        </View>
      </View>

      <Text style={[styles.section, { color: palette.textMuted }]}>Order History</Text>
      {orders.map((o) => (
        <View key={o.order_number} style={[styles.card, { backgroundColor: palette.surface, borderColor: palette.border }]}>
          <View style={styles.row}>
            <Text style={{ color: palette.text, fontWeight: "600", fontSize: 14 }}>{o.order_number}</Text>
            <Text style={{ color: palette.text, fontSize: 14 }}>{o.total_formatted}</Text>
          </View>
          <Text style={{ color: palette.textMuted, fontSize: 12, marginTop: 4 }}>
            {o.status} · {o.payment_status} · {o.created_at}
          </Text>
        </View>
      ))}
      {orders.length === 0 && (
        <Text style={{ color: palette.textMuted, fontSize: 13 }}>No orders placed yet.</Text>
      )}

      <TouchableOpacity onPress={logout} style={[styles.signOutBtn, { borderColor: palette.border }]}>
        <Text style={{ color: palette.danger, fontWeight: "600", fontSize: 14 }}>Sign Out</Text>
      </TouchableOpacity>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  content: { padding: 20, gap: 12, paddingBottom: 44 },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  card: { borderRadius: 18, borderWidth: 1, padding: 16 },
  row: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  section: { fontSize: 11, letterSpacing: 2, textTransform: "uppercase", marginTop: 8 },
  signOutBtn: { borderWidth: 1, borderRadius: 999, paddingVertical: 14, alignItems: "center", marginTop: 12 },
});
