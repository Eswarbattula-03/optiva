import * as Haptics from "expo-haptics";
import React, { useEffect, useState } from "react";
import {
  Alert,
  Image,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { apiRequest, resolveMediaUrl } from "../config/api";
import { useTheme } from "../context/ThemeContext";
import { CartItem, Product } from "../types/models";

export const StoreScreen: React.FC = () => {
  const { palette } = useTheme();
  const [products, setProducts] = useState<Product[]>([]);
  const [query, setQuery] = useState("");
  const [cartItems, setCartItems] = useState<CartItem[]>([]);
  const [cartCount, setCartCount] = useState(0);
  const [cartTotal, setCartTotal] = useState("₹0");
  const [showCart, setShowCart] = useState(false);

  const loadProducts = async (q = "") => {
    try {
      const res = await apiRequest<{ products: Product[] }>(
        `/api/mobile/products/${q ? `?q=${encodeURIComponent(q)}` : ""}`
      );
      setProducts(res.products || []);
    } catch {}
  };

  const loadCart = async () => {
    try {
      const res = await apiRequest<any>("/api/mobile/cart/");
      setCartItems(res.items || []);
      setCartCount(res.item_count || 0);
      setCartTotal(res.grand_total_formatted || "₹0");
    } catch {}
  };

  useEffect(() => {
    loadProducts();
    loadCart();
  }, []);

  const addToCart = async (p: Product) => {
    await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    const res = await apiRequest<any>("/api/mobile/cart/", {
      method: "POST",
      body: JSON.stringify({
        action: "add",
        product_id: p.id,
        quantity: 1,
        selected_finish: p.finishes?.[0]?.name || "",
      }),
    });
    setCartItems(res.items || []);
    setCartCount(res.item_count || 0);
    setCartTotal(res.grand_total_formatted || "₹0");
    Alert.alert("Added to Bag", `${p.name} added.`);
  };

  const removeItem = async (id: number) => {
    const res = await apiRequest<any>("/api/mobile/cart/", {
      method: "POST",
      body: JSON.stringify({ action: "remove", item_id: id }),
    });
    setCartItems(res.items || []);
    setCartCount(res.item_count || 0);
    setCartTotal(res.grand_total_formatted || "₹0");
  };

  const checkoutCOD = async () => {
    try {
      const res = await apiRequest<any>("/api/mobile/checkout/", {
        method: "POST",
        body: JSON.stringify({ payment_method: "cod" }),
      });
      setShowCart(false);
      loadCart();
      Alert.alert(
        "Order Confirmed",
        `Order ${res.order_number}\nTracking: ${res.tracking_number}\nTotal: ${res.total_formatted}\n(Cash on Delivery)`
      );
    } catch (e: any) {
      Alert.alert("Checkout", e?.message || "Unable to complete checkout.");
    }
  };

  return (
    <View style={{ flex: 1, backgroundColor: palette.bg }}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.topRow}>
          <Text style={[styles.heading, { color: palette.text }]}>Store</Text>
          <TouchableOpacity
            onPress={() => { loadCart(); setShowCart(true); }}
            style={[styles.bagBtn, { backgroundColor: palette.buttonBg }]}
          >
            <Text style={{ color: palette.buttonText, fontSize: 12, fontWeight: "600" }}>
              Bag ({cartCount})
            </Text>
          </TouchableOpacity>
        </View>

        <TextInput
          placeholder="Search OPTIVA devices..."
          placeholderTextColor={palette.textMuted}
          value={query}
          onChangeText={(t) => { setQuery(t); loadProducts(t); }}
          style={[styles.search, { color: palette.text, borderColor: palette.border, backgroundColor: palette.surface }]}
        />

        {products.map((p) => (
          <View key={p.id} style={[styles.card, { backgroundColor: palette.surface, borderColor: palette.border }]}>
            {p.image_url ? <Image source={{ uri: resolveMediaUrl(p.image_url) }} style={styles.img} /> : null}
            <View style={{ padding: 16 }}>
              <Text style={{ color: palette.textMuted, fontSize: 10, letterSpacing: 1.8, textTransform: "uppercase" }}>
                {p.category}
              </Text>
              <Text style={{ color: palette.text, fontSize: 18, fontWeight: "600", marginTop: 4 }}>{p.name}</Text>
              <Text style={{ color: palette.textSecondary, fontSize: 13, marginTop: 4 }}>{p.tagline || p.short_description}</Text>
              <View style={styles.priceRow}>
                <Text style={{ color: palette.text, fontSize: 17, fontWeight: "600" }}>{p.price_formatted}</Text>
                <TouchableOpacity
                  onPress={() => addToCart(p)}
                  disabled={!p.in_stock}
                  style={[styles.addBtn, { backgroundColor: palette.buttonBg }]}
                >
                  <Text style={{ color: palette.buttonText, fontWeight: "600", fontSize: 12 }}>
                    {p.in_stock ? "Add to Bag" : "Sold Out"}
                  </Text>
                </TouchableOpacity>
              </View>
            </View>
          </View>
        ))}
      </ScrollView>

      <Modal visible={showCart} animationType="slide" presentationStyle="pageSheet">
        <View style={{ flex: 1, backgroundColor: palette.bg, padding: 20 }}>
          <View style={styles.topRow}>
            <Text style={[styles.heading, { color: palette.text }]}>Your Bag</Text>
            <TouchableOpacity onPress={() => setShowCart(false)}>
              <Text style={{ color: palette.textSecondary, fontSize: 14 }}>Close</Text>
            </TouchableOpacity>
          </View>
          <ScrollView style={{ flex: 1, marginVertical: 14 }}>
            {cartItems.map((it) => (
              <View key={it.id} style={[styles.cartRow, { borderColor: palette.border }]}>
                <View style={{ flex: 1 }}>
                  <Text style={{ color: palette.text, fontWeight: "500" }}>{it.quantity}× {it.name}</Text>
                  <Text style={{ color: palette.textMuted, fontSize: 12 }}>{it.line_total_formatted}</Text>
                </View>
                <TouchableOpacity onPress={() => removeItem(it.id)}>
                  <Text style={{ color: palette.danger, fontSize: 12 }}>Remove</Text>
                </TouchableOpacity>
              </View>
            ))}
            {cartItems.length === 0 && (
              <Text style={{ color: palette.textMuted, textAlign: "center", marginTop: 40 }}>Your bag is empty.</Text>
            )}
          </ScrollView>
          {cartItems.length > 0 && (
            <View style={{ gap: 12 }}>
              <View style={styles.topRow}>
                <Text style={{ color: palette.textSecondary, fontSize: 15 }}>Total</Text>
                <Text style={{ color: palette.text, fontSize: 20, fontWeight: "600" }}>{cartTotal}</Text>
              </View>
              <TouchableOpacity onPress={checkoutCOD} style={[styles.checkoutBtn, { backgroundColor: palette.buttonBg }]}>
                <Text style={{ color: palette.buttonText, fontWeight: "600", fontSize: 15 }}>Place Order (Cash on Delivery)</Text>
              </TouchableOpacity>
              <Text style={{ color: palette.textMuted, fontSize: 11, textAlign: "center" }}>
                Online Razorpay payments available via web checkout or live mobile SDK keys.
              </Text>
            </View>
          )}
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  content: { padding: 20, gap: 14, paddingBottom: 40 },
  topRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  heading: { fontSize: 26, fontWeight: "600", letterSpacing: -0.6 },
  bagBtn: { borderRadius: 999, paddingHorizontal: 14, paddingVertical: 8 },
  search: { borderWidth: 1, borderRadius: 14, paddingHorizontal: 14, paddingVertical: 11, fontSize: 14 },
  card: { borderRadius: 20, borderWidth: 1, overflow: "hidden" },
  img: { width: "100%", height: 190, backgroundColor: "#050506" },
  priceRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginTop: 14 },
  addBtn: { borderRadius: 999, paddingHorizontal: 16, paddingVertical: 9 },
  cartRow: { flexDirection: "row", alignItems: "center", paddingVertical: 14, borderBottomWidth: 1 },
  checkoutBtn: { borderRadius: 999, paddingVertical: 15, alignItems: "center" },
});
