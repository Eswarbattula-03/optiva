import { Ionicons } from "@expo/vector-icons";
import { useFocusEffect, useNavigation } from "@react-navigation/native";
import React, { useCallback, useState } from "react";
import {
  Image,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { apiRequest, resolveMediaUrl } from "../config/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { OptivaDevice, Product } from "../types/models";

export const DashboardScreen: React.FC = () => {
  const { palette } = useTheme();
  const { user } = useAuth();
  const nav = useNavigation<any>();
  const [refreshing, setRefreshing] = useState(false);
  const [devices, setDevices] = useState<OptivaDevice[]>([]);
  const [connected, setConnected] = useState(0);
  const [storageMB, setStorageMB] = useState(0);
  const [posterUrl, setPosterUrl] = useState("");
  const [featured, setFeatured] = useState<Product[]>([]);

  const load = async () => {
    try {
      const res = await apiRequest<any>("/api/mobile/dashboard/");
      setDevices(res.devices || []);
      setConnected(res.connected_devices || 0);
      setStorageMB(res.storage_used_mb || 0);
      setPosterUrl(res.hero_poster_url || "");
      setFeatured(res.featured_products || []);
    } catch {}
  };

  useFocusEffect(useCallback(() => { load(); }, []));

  const onRefresh = async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  };

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: palette.bg }}
      contentContainerStyle={styles.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={palette.text} />}
    >
      <View style={styles.topRow}>
        <View>
          <Text style={[styles.eyebrow, { color: palette.textMuted }]}>OPTIVA OS</Text>
          <Text style={[styles.heading, { color: palette.text }]}>
            Hello, {user?.first_name || user?.username}.
          </Text>
        </View>
        <TouchableOpacity
          onPress={() => nav.navigate("Assistant")}
          style={[styles.iconPill, { backgroundColor: palette.pillBg, borderColor: palette.border }]}
        >
          <Ionicons name="sparkles-outline" size={18} color={palette.text} />
        </TouchableOpacity>
      </View>

      {/* Virtual Cinema Feature Card */}
      <TouchableOpacity onPress={() => nav.navigate("Cinema")} style={styles.heroCard} activeOpacity={0.9}>
        {posterUrl ? <Image source={{ uri: resolveMediaUrl(posterUrl) }} style={styles.heroImg} /> : null}
        <View style={styles.heroScrim} />
        <View style={styles.heroBody}>
          <Text style={styles.heroEyebrow}>VIRTUAL CINEMA</Text>
          <Text style={styles.heroTitle}>OPTIVA Brand Film</Text>
          <Text style={styles.heroSub}>Tap to enter widescreen screening</Text>
        </View>
      </TouchableOpacity>

      {/* Quick Launch Tiles */}
      <View style={styles.grid}>
        {[
          { label: "Devices", sub: `${connected} online`, icon: "glasses-outline", target: "Devices" },
          { label: "Workspace", sub: "3D Windows", icon: "albums-outline", target: "Workspace" },
          { label: "Cloud Vault", sub: `${storageMB} MB`, icon: "cloud-outline", target: "Cloud" },
          { label: "AI Assistant", sub: "Concierge", icon: "sparkles-outline", target: "Assistant" },
        ].map((item) => (
          <TouchableOpacity
            key={item.label}
            onPress={() => nav.navigate(item.target)}
            style={[styles.tile, { backgroundColor: palette.surface, borderColor: palette.border }]}
          >
            <Ionicons name={item.icon as any} size={22} color={palette.text} />
            <Text style={[styles.tileTitle, { color: palette.text }]}>{item.label}</Text>
            <Text style={[styles.tileSub, { color: palette.textMuted }]}>{item.sub}</Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Connected Hardware */}
      <Text style={[styles.sectionTitle, { color: palette.text }]}>Paired Hardware</Text>
      <View style={[styles.panel, { backgroundColor: palette.surface, borderColor: palette.border }]}>
        {devices.map((d, i) => (
          <View
            key={d.id}
            style={[
              styles.deviceRow,
              i < devices.length - 1 && { borderBottomWidth: 1, borderBottomColor: palette.border },
            ]}
          >
            <View>
              <Text style={{ color: palette.text, fontWeight: "500", fontSize: 14 }}>{d.name}</Text>
              <Text style={{ color: palette.textMuted, fontSize: 12 }}>
                {d.serial_number} · v{d.firmware_version}
              </Text>
            </View>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <View
                style={{
                  width: 7,
                  height: 7,
                  borderRadius: 4,
                  backgroundColor: d.status === "connected" ? palette.success : palette.warning,
                }}
              />
              <Text style={{ color: palette.textSecondary, fontSize: 13 }}>{d.battery_level}%</Text>
            </View>
          </View>
        ))}
      </View>

      {/* Featured Lineup */}
      <Text style={[styles.sectionTitle, { color: palette.text }]}>Collection</Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12 }}>
        {featured.map((p) => (
          <TouchableOpacity
            key={p.id}
            onPress={() => nav.navigate("Store")}
            style={[styles.prodCard, { backgroundColor: palette.surface, borderColor: palette.border }]}
          >
            {p.image_url ? <Image source={{ uri: resolveMediaUrl(p.image_url) }} style={styles.prodImg} /> : null}
            <View style={{ padding: 12 }}>
              <Text numberOfLines={1} style={{ color: palette.text, fontWeight: "500", fontSize: 13 }}>
                {p.name}
              </Text>
              <Text style={{ color: palette.textSecondary, fontSize: 12, marginTop: 2 }}>
                {p.price_formatted}
              </Text>
            </View>
          </TouchableOpacity>
        ))}
      </ScrollView>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  content: { padding: 20, paddingBottom: 36, gap: 14 },
  topRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginTop: 6 },
  eyebrow: { fontSize: 10, letterSpacing: 2.5, fontWeight: "600", marginBottom: 4 },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  iconPill: { width: 40, height: 40, borderRadius: 20, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  heroCard: { height: 210, borderRadius: 22, overflow: "hidden", backgroundColor: "#09090b", justifyContent: "flex-end" },
  heroImg: { position: "absolute", width: "100%", height: "100%" },
  heroScrim: { position: "absolute", width: "100%", height: "100%", backgroundColor: "rgba(0,0,0,0.42)" },
  heroBody: { padding: 20 },
  heroEyebrow: { color: "#d4d4d8", fontSize: 10, letterSpacing: 2.2, marginBottom: 4 },
  heroTitle: { color: "#ffffff", fontSize: 22, fontWeight: "600" },
  heroSub: { color: "#d4d4d8", fontSize: 12, marginTop: 2 },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  tile: { width: "48.3%", borderRadius: 18, borderWidth: 1, padding: 16, gap: 6 },
  tileTitle: { fontSize: 14, fontWeight: "600", marginTop: 6 },
  tileSub: { fontSize: 11 },
  sectionTitle: { fontSize: 16, fontWeight: "600", marginTop: 6 },
  panel: { borderRadius: 18, borderWidth: 1, paddingHorizontal: 16 },
  deviceRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingVertical: 14 },
  prodCard: { width: 170, borderRadius: 16, borderWidth: 1, overflow: "hidden" },
  prodImg: { width: "100%", height: 110, backgroundColor: "#050506" },
});
