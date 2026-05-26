export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
}

export interface UserProfile {
  user_id: number;
  first_name: string | null;
  last_name: string | null;
  email: string;
  phone: string | null;
  preferences: UserPreferences | null;
}

export interface UserPreferences {
  preference_id: number;
  preferred_city: string | null;
  max_travel_km: number | null;
  budget_range: string | null;
  indoor_outdoor: "indoor" | "outdoor" | "both" | null;
}

export interface PreferencesInput {
  preferred_city: string | null;
  max_travel_km: number | null;
  budget_range: string | null;
  indoor_outdoor: "indoor" | "outdoor" | "both" | null;
}

export interface VenueRead {
  venue_id: number;
  user_id: number | null;
  name: string | null;
  address: string;
  city: string;
  capacity: number;
  latitude: number;
  longitude: number;
  price_range: string | null;
}

export interface VenueInput {
  name: string | null;
  address: string;
  city: string;
  capacity: number;
  latitude: number;
  longitude: number;
  price_range: string | null;
}

export interface VenueAvailability {
  venue_id: number;
  date: string;
  is_available: boolean;
  conflicts: { event_id: number; title: string | null; event_date: string | null }[];
}

export interface VenueReview {
  rating_id: number;
  user_id: number | null;
  venue_id: number | null;
  rating: number;
  review: string | null;
}

export interface VenueReviews {
  venue_id: number;
  average_rating: number | null;
  rating_count: number;
  reviews: VenueReview[];
}

export interface EventRead {
  event_id: number;
  creator_id: number | null;
  title: string | null;
  description: string | null;
  event_date: string | null;
  capacity: number | null;
  rsvp_deadline: string | null;
  venue_id: number | null;
  venue: VenueRead | null;
}

export interface EventInput {
  title: string;
  description: string | null;
  event_date: string;
  capacity: number | null;
  rsvp_deadline: string | null;
  venue_id: number;
}

export interface EventPatch {
  title?: string | null;
  description?: string | null;
  event_date?: string | null;
  capacity?: number | null;
  rsvp_deadline?: string | null;
  venue_id?: number | null;
}

export type RsvpStatus = "going" | "not_going" | "maybe";

export interface RsvpRead {
  event_guest_id: number;
  event_id: number | null;
  user_id: number | null;
  rsvp_status: RsvpStatus;
  rsvp_time: string | null;
  qr_token: string | null;
}

export interface EventGuestRead {
  event_guest_id: number;
  event_id: number | null;
  user_id: number | null;
  rsvp_status: RsvpStatus;
  rsvp_time: string | null;
  qr_token: string | null;
}

export interface WaitlistRead {
  waitlist_id: number;
  event_id: number | null;
  user_id: number | null;
  position: number;
  added_at: string | null;
}

export interface CheckinRead {
  checkin_id: number;
  event_id: number | null;
  user_id: number | null;
  qr_token: string | null;
  checked_in: boolean;
  checkin_time: string | null;
}

export interface AttendanceStats {
  event_id: number;
  going: number;
  maybe: number;
  not_going: number;
  checked_in: number;
}

export interface ReminderRead {
  reminder_id: number;
  event_id: number | null;
  reminder_type: "email" | "sms" | "push";
  scheduled_time: string | null;
  sent: boolean;
}

export interface ReminderInput {
  event_id: number;
  reminder_type: "email" | "sms" | "push";
  scheduled_time: string;
}

export interface RegisterInput {
  first_name: string | null;
  last_name: string | null;
  email: string;
  phone: string | null;
  password: string;
}
