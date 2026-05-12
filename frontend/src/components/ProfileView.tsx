import { useState, useEffect } from "react";
import { usersApi } from "../library/api";
import type { UserProfile, ReminderRead } from "../types";
import { Button, Input, Select, Alert, Card, SectionHeader, Spinner, Badge } from "./ui";

export default function ProfileView() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [notifications, setNotifications] = useState<ReminderRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [notifLoading, setNotifLoading] = useState(false);
  const [error, setError] = useState("");
  const [prefSuccess, setPrefSuccess] = useState("");
  const [prefLoading, setPrefLoading] = useState(false);
  const [prefs, setPrefs] = useState({
    preferred_city: "",
    max_travel_km: "",
    budget_range: "",
    indoor_outdoor: "",
  });

  useEffect(() => {
    usersApi.getProfile()
      .then(p => {
        setProfile(p);
        if (p.preferences) {
          setPrefs({
            preferred_city: p.preferences.preferred_city ?? "",
            max_travel_km: p.preferences.max_travel_km != null ? String(p.preferences.max_travel_km) : "",
            budget_range: p.preferences.budget_range ?? "",
            indoor_outdoor: p.preferences.indoor_outdoor ?? "",
          });
        }
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  async function loadNotifications() {
    setNotifLoading(true);
    try { setNotifications(await usersApi.getNotifications()); }
    catch (e: any) { setError(e.message); }
    finally { setNotifLoading(false); }
  }

  async function savePrefs(e: React.FormEvent) {
    e.preventDefault(); setError(""); setPrefSuccess(""); setPrefLoading(true);
    try {
      const updated = await usersApi.savePreferences({
        preferred_city: prefs.preferred_city || null,
        max_travel_km: prefs.max_travel_km ? parseFloat(prefs.max_travel_km) : null,
        budget_range: prefs.budget_range || null,
        indoor_outdoor: (prefs.indoor_outdoor as any) || null,
      });
      setProfile(updated);
      setPrefSuccess("Preferences saved!");
    } catch (e: any) { setError(e.message); }
    finally { setPrefLoading(false); }
  }

  if (loading) return <Spinner />;
  if (!profile) return <Alert message={error || "Failed to load profile"} />;

  const displayName = [profile.first_name, profile.last_name].filter(Boolean).join(" ") || profile.email;
  const initials = displayName.slice(0, 2).toUpperCase();

  return (
    <div className="max-w-2xl space-y-4">
      {/* Profile card */}
      <Card>
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-full bg-violet-700 flex items-center justify-center text-white font-bold text-lg shrink-0">
            {initials}
          </div>
          <div>
            <p className="text-base font-semibold text-zinc-100">{displayName}</p>
            <p className="text-sm text-zinc-400">{profile.email}</p>
            {profile.phone && <p className="text-xs text-zinc-500">{profile.phone}</p>}
          </div>
        </div>
        {error && <Alert message={error} className="mt-3" />}
      </Card>

      {/* Preferences */}
      <Card>
        <SectionHeader title="Event Preferences" />
        <form onSubmit={savePrefs} className="space-y-4">
          <Input
            label="Preferred City"
            value={prefs.preferred_city}
            onChange={e => setPrefs(p => ({ ...p, preferred_city: e.target.value }))}
            placeholder="e.g. San Francisco"
          />
          <Input
            label="Max Travel (km)"
            type="number"
            value={prefs.max_travel_km}
            onChange={e => setPrefs(p => ({ ...p, max_travel_km: e.target.value }))}
            placeholder="50"
          />
          <Input
            label="Budget Range"
            value={prefs.budget_range}
            onChange={e => setPrefs(p => ({ ...p, budget_range: e.target.value }))}
            placeholder="$–$$$$"
          />
          <Select
            label="Indoor / Outdoor"
            value={prefs.indoor_outdoor}
            onChange={e => setPrefs(p => ({ ...p, indoor_outdoor: e.target.value }))}
            options={[
              { value: "", label: "No preference" },
              { value: "indoor", label: "Indoor" },
              { value: "outdoor", label: "Outdoor" },
              { value: "both", label: "Both" },
            ]}
          />
          {prefSuccess && <Alert type="success" message={prefSuccess} />}
          <Button type="submit" loading={prefLoading}>Save Preferences</Button>
        </form>
      </Card>

      {/* Notifications */}
      <Card>
        <div className="flex items-center justify-between mb-3">
          <SectionHeader title="Notifications" />
          <Button size="sm" variant="secondary" loading={notifLoading} onClick={loadNotifications}>Load</Button>
        </div>
        {notifications.length === 0 && !notifLoading && (
          <p className="text-sm text-zinc-500 text-center py-4">No notifications loaded.</p>
        )}
        {notifLoading && <Spinner />}
        <div className="space-y-2">
          {notifications.map(n => (
            <div key={n.reminder_id} className="flex items-center justify-between bg-zinc-800 rounded-lg px-3 py-2">
              <div>
                <div className="flex items-center gap-2">
                  <Badge label={n.reminder_type.toUpperCase()} variant="info" />
                  <span className="text-xs text-zinc-400">Event #{n.event_id}</span>
                </div>
                {n.scheduled_time && (
                  <p className="text-xs text-zinc-500 mt-0.5">{new Date(n.scheduled_time).toLocaleString()}</p>
                )}
              </div>
              <Badge label={n.sent ? "Sent" : "Pending"} variant={n.sent ? "success" : "warning"} />
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
