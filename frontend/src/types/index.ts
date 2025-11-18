// User types
export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
  role: 'admin' | 'manager' | 'creator' | 'viewer';
  is_active: boolean;
  is_verified: boolean;
  timezone: string;
  avatar_url: string | null;
  created_at: string;
}

// Content types
export type ContentStatus = 'draft' | 'pending_approval' | 'approved' | 'scheduled' | 'publishing' | 'published' | 'failed';
export type ContentType = 'video' | 'short' | 'reel' | 'post' | 'story';
export type Platform = 'tiktok' | 'youtube' | 'youtube_shorts';

export interface ContentVersion {
  id: number;
  content_id: number;
  platform: Platform;
  title: string | null;
  description: string | null;
  hashtags: string[];
  thumbnail_url: string | null;
  settings: Record<string, unknown>;
  created_at: string;
}

export interface Content {
  id: number;
  title: string;
  description: string | null;
  content_type: ContentType;
  status: ContentStatus;
  media_url: string | null;
  thumbnail_url: string | null;
  tags: string[];
  hashtags: string[];
  mentions: string[];
  views: number;
  likes: number;
  comments: number;
  shares: number;
  owner_id: number;
  created_at: string;
  updated_at: string;
  versions: ContentVersion[];
}

// Calendar types
export interface ScheduledPost {
  id: number;
  content_id: number;
  platform: Platform;
  scheduled_time: string;
  published_time: string | null;
  status: 'scheduled' | 'publishing' | 'published' | 'failed';
  error_message: string | null;
  platform_post_id: string | null;
  platform_url: string | null;
  reminder_sent: boolean;
  reminder_time: string | null;
  created_at: string;
}

export interface TimeSlot {
  id: number;
  user_id: number;
  platform: Platform;
  day_of_week: number;
  hour: number;
  minute: number;
  engagement_score: number;
  is_optimal: boolean;
}

export interface OptimalTime {
  platform: Platform;
  day_of_week: number;
  hour: number;
  minute: number;
  engagement_score: number;
  reason: string;
}

// Trend types
export type TrendType = 'sound' | 'hashtag' | 'topic' | 'challenge' | 'format';
export type TrendPlatform = 'tiktok' | 'youtube';

export interface TrendHistory {
  id: number;
  trend_id: number;
  views: number;
  videos: number;
  velocity: number;
  rank: number | null;
  recorded_at: string;
}

export interface Trend {
  id: number;
  platform: TrendPlatform;
  trend_type: TrendType;
  name: string;
  external_id: string | null;
  current_views: number;
  current_videos: number;
  velocity: number;
  prediction_score: number;
  category: string | null;
  region: string | null;
  audio_url: string | null;
  thumbnail_url: string | null;
  description: string | null;
  related_keywords: string[];
  is_active: boolean;
  first_seen: string;
  last_updated: string;
  history: TrendHistory[];
}

export interface ContentIdea {
  id: number;
  user_id: number;
  trend_id: number | null;
  title: string;
  description: string | null;
  hook: string | null;
  key_points: string[];
  call_to_action: string | null;
  suggested_hashtags: string[];
  suggested_sounds: string[];
  estimated_duration: number | null;
  relevance_score: number;
  trend_alignment_score: number;
  is_used: boolean;
  is_saved: boolean;
  created_at: string;
}

// Platform types
export interface PlatformConnection {
  id: number;
  user_id: number;
  platform: Platform;
  platform_user_id: string | null;
  platform_username: string | null;
  platform_display_name: string | null;
  platform_avatar_url: string | null;
  scopes: string[];
  is_active: boolean;
  last_used: string | null;
  followers_count: number;
  following_count: number;
  created_at: string;
}

// Notification types
export type NotificationType = 'reminder' | 'approval_request' | 'approval_status' | 'publish_success' | 'publish_failed' | 'trend_alert' | 'competitor_alert';

export interface Notification {
  id: number;
  user_id: number;
  notification_type: NotificationType;
  title: string;
  message: string | null;
  channel: 'email' | 'slack' | 'in_app';
  is_sent: boolean;
  sent_at: string | null;
  is_read: boolean;
  read_at: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

// API response types
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
