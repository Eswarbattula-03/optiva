export type ThemeMode = "dark" | "light";
export type WorkspaceEnv = "obsidian" | "gallery" | "horizon";

export interface OptivaUser {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  role: string;
  theme: ThemeMode;
  workspace_environment: WorkspaceEnv;
  notifications_enabled: boolean;
  spatial_audio_enabled: boolean;
  auto_connect_devices: boolean;
}

export interface OptivaDevice {
  id: number;
  name: string;
  device_type: string;
  device_type_label: string;
  serial_number: string;
  firmware_version: string;
  battery_level: number;
  signal_strength: number;
  status: "connected" | "standby" | "offline";
  calibrated: boolean;
}

export interface WorkspaceWindow {
  id: number;
  title: string;
  content: string;
  window_type: string;
  pos_x?: number;
  pos_y?: number;
}

export interface Product {
  id: number;
  name: string;
  slug: string;
  sku: string;
  category: string;
  category_slug: string;
  tagline: string;
  short_description: string;
  description: string;
  price: number;
  price_formatted: string;
  stock: number;
  in_stock: boolean;
  badge: string;
  archetype: string;
  weight: string;
  warranty: string;
  finishes: { name: string; hex: string }[];
  specifications: Record<string, string>;
  highlights: string[];
  image_url: string;
  average_rating: number;
}

export interface CartItem {
  id: number;
  product_id: number;
  name: string;
  selected_finish: string;
  quantity: number;
  unit_price: number;
  line_total_formatted: string;
  image_url: string;
}

export interface CloudFile {
  id: number;
  title: string;
  folder: string;
  file_ext: string;
  human_size: string;
  is_starred: boolean;
  url: string;
}

export interface FilmItem {
  id: string;
  title: string;
  subtitle: string;
  video_url: string;
  poster_url: string;
}

export interface OrderSummary {
  order_number: string;
  total_formatted: string;
  status: string;
  payment_status: string;
  created_at: string;
}
