import type {
  TokenResponse, UserProfile, PreferencesInput, VenueRead, VenueInput,
  VenueAvailability, VenueReviews, EventRead, EventInput, EventPatch,
  RsvpStatus, RsvpRead, EventGuestRead, WaitlistRead, CheckinRead,
  AttendanceStats, ReminderRead, ReminderInput, RegisterInput
} from "../types";

const BASE = "/api/v1";

function getToken(): string | null {
  return localStorage.getItem("access_token");
}

export function clearAuth() {
  localStorage.removeItem("access_token");
}

async function req<T>(
  path: string,
  options: RequestInit = {},
  auth = false
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> || {}),
  };
  if (auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    clearAuth();
    window.dispatchEvent(new Event("auth:expired"));
    throw new Error("Unauthorized");
  }
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      msg = err?.detail ?? JSON.stringify(err);
    } catch {}
    throw new Error(msg);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// Auth
export const authApi = {
  register: (data: RegisterInput) =>
    req<UserProfile>("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (email: string, password: string) =>
    req<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
};

// Users
export const usersApi = {
  getProfile: () => req<UserProfile>("/users/profile", {}, true),
  savePreferences: (data: PreferencesInput) =>
    req<UserProfile>("/users/profile/preferences", { method: "POST", body: JSON.stringify(data) }, true),
  getNotifications: () => req<ReminderRead[]>("/users/notifications", {}, true),
};

// Venues
export const venuesApi = {
  list: () => req<VenueRead[]>("/venues"),
  create: (data: VenueInput) =>
    req<VenueRead>("/venues", { method: "POST", body: JSON.stringify(data) }, true),
  patch: (venue_id: number, data: Partial<VenueInput>) =>
    req<VenueRead>(`/venues/${venue_id}`, { method: "PATCH", body: JSON.stringify(data) }, true),
  delete: (venue_id: number) =>
    req<void>(`/venues/${venue_id}`, { method: "DELETE" }, true),
  checkAvailability: (venue_id: number, date: string) =>
    req<VenueAvailability>(`/venues/${venue_id}/availability?date=${date}`),
  getReviews: (venue_id: number) =>
    req<VenueReviews>(`/venues/${venue_id}/reviews`),
  addRating: (venue_id: number, rating: number, review: string | null) =>
    req(`/venues/${venue_id}/ratings`, { method: "POST", body: JSON.stringify({ rating, review }) }, true),
};

// Events
export const eventsApi = {
  list: (usePreferences = false) =>
    req<EventRead[]>(`/events?use_preferences=${usePreferences}`, {}, true),
  create: (data: EventInput) =>
    req<EventRead>("/events", { method: "POST", body: JSON.stringify(data) }, true),
  get: (event_id: number) => req<EventRead>(`/events/${event_id}`),
  patch: (event_id: number, data: EventPatch) =>
    req<EventRead>(`/events/${event_id}`, { method: "PATCH", body: JSON.stringify(data) }, true),
  delete: (event_id: number) =>
    req<void>(`/events/${event_id}`, { method: "DELETE" }, true),
  rsvp: (event_id: number, rsvp_status: RsvpStatus) =>
    req<RsvpRead>(`/events/${event_id}/rsvp`, { method: "POST", body: JSON.stringify({ rsvp_status }) }, true),
  deleteRsvp: (event_id: number) =>
    req<void>(`/events/${event_id}/rsvp`, { method: "DELETE" }, true),
  getGuests: (event_id: number) =>
    req<EventGuestRead[]>(`/events/${event_id}/guests`, {}, true),
  joinWaitlist: (event_id: number) =>
    req<WaitlistRead>(`/events/${event_id}/waitlist`, { method: "POST" }, true),
  checkin: (event_id: number, qr_token: string) =>
    req<CheckinRead>(`/events/${event_id}/checkin`, { method: "POST", body: JSON.stringify({ qr_token }) }, true),
  getAttendance: (event_id: number) =>
    req<AttendanceStats>(`/events/${event_id}/attendance`, {}, true),
};

// Reminders
export const remindersApi = {
  schedule: (data: ReminderInput) =>
    req<ReminderRead>("/reminders/schedule", { method: "POST", body: JSON.stringify(data) }, true),
};
