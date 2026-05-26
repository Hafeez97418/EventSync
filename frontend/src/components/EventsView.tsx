import { useState, useEffect, useCallback } from "react";
import { eventsApi, venuesApi } from "../library/api";
import type { EventRead, VenueRead, RsvpStatus, AttendanceStats, EventGuestRead } from "../types";
import { Button, Input, Textarea, Select, Modal, Alert, Badge, Card, SectionHeader, Spinner } from "./ui";
import { remindersApi } from "../library/api";

interface EventsViewProps {
  currentUserId: number | null;
}

function rsvpBadge(status: RsvpStatus) {
  const map: Record<RsvpStatus, { label: string; variant: "success" | "warning" | "danger" }> = {
    going: { label: "Going", variant: "success" },
    maybe: { label: "Maybe", variant: "warning" },
    not_going: { label: "Not Going", variant: "danger" },
  };
  return <Badge label={map[status].label} variant={map[status].variant} />;
}

export default function EventsView({ currentUserId }: EventsViewProps) {
  const [events, setEvents] = useState<EventRead[]>([]);
  const [venues, setVenues] = useState<VenueRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [usePrefs, setUsePrefs] = useState(false);

  const [selectedEvent, setSelectedEvent] = useState<EventRead | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [showEdit, setShowEdit] = useState(false);

  const fetchEvents = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ev, vn] = await Promise.all([eventsApi.list(usePrefs), venuesApi.list()]);
      setEvents(ev);
      setVenues(vn);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [usePrefs]);

  useEffect(() => { fetchEvents(); }, [fetchEvents]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 h-full">
      {/* Left: list */}
      <div className="lg:col-span-1 flex flex-col gap-3">
        <SectionHeader
          title="Events"
          action={
            <div className="flex items-center gap-2">
              <label className="flex items-center gap-1.5 text-xs text-zinc-400 cursor-pointer select-none">
                <input type="checkbox" checked={usePrefs} onChange={e => setUsePrefs(e.target.checked)} className="accent-violet-500" />
                My prefs
              </label>
              <Button size="sm" onClick={() => setShowCreate(true)}>+ New</Button>
            </div>
          }
        />
        {error && <Alert message={error} />}
        {loading ? <Spinner /> : (
          <div className="space-y-2 overflow-y-auto">
            {events.length === 0 && <p className="text-sm text-zinc-500 text-center py-8">No events found.</p>}
            {events.map(ev => (
              <Card
                key={ev.event_id}
                className={`cursor-pointer hover:border-violet-600 transition-colors ${selectedEvent?.event_id === ev.event_id ? "border-violet-600" : ""}`}
                onClick={() => setSelectedEvent(ev)}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-zinc-100 truncate">{ev.title ?? "Untitled"}</p>
                    {ev.venue && <p className="text-xs text-zinc-500 truncate">{ev.venue.name ?? ev.venue.city}</p>}
                  </div>
                  {ev.event_date && (
                    <span className="text-xs text-zinc-500 whitespace-nowrap shrink-0">
                      {new Date(ev.event_date).toLocaleDateString()}
                    </span>
                  )}
                </div>
                {ev.rsvp_deadline && (
                  <p className="text-xs text-zinc-600 mt-1">RSVP by {new Date(ev.rsvp_deadline).toLocaleDateString()}</p>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Right: detail */}
      <div className="lg:col-span-2">
        {selectedEvent ? (
          <EventDetail
            event={selectedEvent}
            currentUserId={currentUserId}
            onEdit={() => setShowEdit(true)}
            onDeleted={() => { setSelectedEvent(null); fetchEvents(); }}
          />
        ) : (
          <div className="flex items-center justify-center h-64 text-zinc-600 text-sm border border-dashed border-zinc-800 rounded-xl">
            Select an event to view details
          </div>
        )}
      </div>

      {/* Create modal */}
      <CreateEventModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        venues={venues}
        onCreated={() => { setShowCreate(false); fetchEvents(); }}
      />

      {/* Edit modal */}
      {selectedEvent && (
        <EditEventModal
          open={showEdit}
          onClose={() => setShowEdit(false)}
          event={selectedEvent}
          venues={venues}
          onUpdated={(updated) => { setShowEdit(false); setSelectedEvent(updated); fetchEvents(); }}
        />
      )}
    </div>
  );
}

// ── Event Detail ──────────────────────────────────────────────────────────────
function EventDetail({
  event, currentUserId, onEdit, onDeleted
}: {
  event: EventRead;
  currentUserId: number | null;
  onEdit: () => void;
  onDeleted: () => void;
}) {
  const isOrganizer = event.creator_id === currentUserId;
  const [rsvpStatus, setRsvpStatus] = useState<RsvpStatus | null>(null);
  const [rsvpLoading, setRsvpLoading] = useState(false);
  const [qrToken, setQrToken] = useState("");
  const [checkinMsg, setCheckinMsg] = useState("");
  const [myQrToken, setMyQrToken] = useState("");
  const [waitlistMsg, setWaitlistMsg] = useState("");
  const [guests, setGuests] = useState<EventGuestRead[]>([]);
  const [attendance, setAttendance] = useState<AttendanceStats | null>(null);
  const [orgLoading, setOrgLoading] = useState(false);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [error, setError] = useState("");
  const [showReminder, setShowReminder] = useState(false);

  useEffect(() => {
    setRsvpStatus(null); setCheckinMsg(""); setMyQrToken(""); setWaitlistMsg(""); setError("");
    setGuests([]); setAttendance(null);
  }, [event.event_id]);

  async function handleRsvp(status: RsvpStatus) {
    setRsvpLoading(true); setError("");
    try {
      const r = await eventsApi.rsvp(event.event_id, status);
      setRsvpStatus(status);
      setMyQrToken(status === "going" ? (r.qr_token ?? "") : "");
    } catch (e: any) { setError(e.message); }
    finally { setRsvpLoading(false); }
  }

  async function handleDeleteRsvp() {
    setRsvpLoading(true); setError("");
    try { await eventsApi.deleteRsvp(event.event_id); setRsvpStatus(null); }
    catch (e: any) { setError(e.message); }
    finally { setRsvpLoading(false); }
  }

  async function handleWaitlist() {
    setError("");
    try { const r = await eventsApi.joinWaitlist(event.event_id); setWaitlistMsg(`Added to waitlist at position ${r.position}`); }
    catch (e: any) { setError(e.message); }
  }

  async function handleCheckin(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try { const r = await eventsApi.checkin(event.event_id, qrToken); setCheckinMsg(r.checked_in ? "Checked in!" : "Check-in failed"); }
    catch (e: any) { setError(e.message); }
  }

  async function loadOrganizerData() {
    setOrgLoading(true);
    try {
      const [g, a] = await Promise.all([eventsApi.getGuests(event.event_id), eventsApi.getAttendance(event.event_id)]);
      setGuests(g); setAttendance(a);
    } catch (e: any) { setError(e.message); }
    finally { setOrgLoading(false); }
  }

  async function handleDelete() {
    if (!confirm("Delete this event?")) return;
    setDeleteLoading(true);
    try { await eventsApi.delete(event.event_id); onDeleted(); }
    catch (e: any) { setError(e.message); }
    finally { setDeleteLoading(false); }
  }

  return (
    <div className="space-y-4">
      <Card>
        <div className="flex items-start justify-between gap-4 mb-3">
          <div>
            <h1 className="text-lg font-semibold text-zinc-100">{event.title ?? "Untitled"}</h1>
            {event.description && <p className="text-sm text-zinc-400 mt-1">{event.description}</p>}
          </div>
          {isOrganizer && (
            <div className="flex gap-2 shrink-0">
              <Button size="sm" variant="secondary" onClick={onEdit}>Edit</Button>
              <Button size="sm" variant="danger" loading={deleteLoading} onClick={handleDelete}>Delete</Button>
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
          {event.event_date && (
            <div>
              <p className="text-zinc-500 uppercase tracking-wider mb-0.5">Date</p>
              <p className="text-zinc-200">{new Date(event.event_date).toLocaleString()}</p>
            </div>
          )}
          {event.rsvp_deadline && (
            <div>
              <p className="text-zinc-500 uppercase tracking-wider mb-0.5">RSVP By</p>
              <p className="text-zinc-200">{new Date(event.rsvp_deadline).toLocaleString()}</p>
            </div>
          )}
          {event.capacity && (
            <div>
              <p className="text-zinc-500 uppercase tracking-wider mb-0.5">Capacity</p>
              <p className="text-zinc-200">{event.capacity}</p>
            </div>
          )}
          {event.venue && (
            <div className="col-span-2 sm:col-span-3">
              <p className="text-zinc-500 uppercase tracking-wider mb-0.5">Venue</p>
              <p className="text-zinc-200">{event.venue.name ?? "—"} · {event.venue.address}, {event.venue.city}</p>
            </div>
          )}
        </div>

        {error && <Alert message={error} className="mt-3" />}
      </Card>

      {/* RSVP */}
      <Card>
        <SectionHeader title="My RSVP" />
        <div className="flex flex-wrap gap-2 items-center">
          {(["going", "maybe", "not_going"] as RsvpStatus[]).map(s => (
            <Button
              key={s}
              size="sm"
              variant={rsvpStatus === s ? "primary" : "secondary"}
              loading={rsvpLoading}
              onClick={() => handleRsvp(s)}
            >
              {s === "going" ? "Going" : s === "maybe" ? "Maybe" : "Not Going"}
            </Button>
          ))}
          {rsvpStatus && <Button size="sm" variant="ghost" onClick={handleDeleteRsvp}>Remove</Button>}
          <Button size="sm" variant="ghost" onClick={handleWaitlist}>Join Waitlist</Button>
        </div>
        {rsvpStatus && <p className="text-xs text-zinc-500 mt-2">Current: {rsvpBadge(rsvpStatus)}</p>}
        {waitlistMsg && <p className="text-xs text-emerald-400 mt-2">{waitlistMsg}</p>}
      </Card>

      {/* Check-in */}
      {isOrganizer && (
        <Card>
        <SectionHeader title="Check-In" />
        <form onSubmit={handleCheckin} className="flex gap-2">
          <Input
            placeholder="QR token"
            value={qrToken}
            onChange={e => setQrToken(e.target.value)}
            className="flex-1"
          />
          <Button type="submit" size="sm">Check In</Button>
        </form>
        {checkinMsg && <p className="text-xs text-emerald-400 mt-2">{checkinMsg}</p>}
        </Card>
      )}

      {!isOrganizer && myQrToken && (
        <Card>
          <SectionHeader title="Your QR Token" />
          <p className="text-xs text-zinc-400 mb-2">
            Share this with the organizer or present it at check-in.
          </p>
          <div className="rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 font-mono text-xs text-zinc-200 break-all">
            {myQrToken}
          </div>
        </Card>
      )}

      {/* Organizer section */}
      {isOrganizer && (
        <Card>
          <div className="flex items-center justify-between mb-3">
            <SectionHeader title="Organizer Tools" />
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" loading={orgLoading} onClick={loadOrganizerData}>Load Stats</Button>
              <Button size="sm" variant="secondary" onClick={() => setShowReminder(true)}>+ Reminder</Button>
            </div>
          </div>

          {attendance && (
            <div className="grid grid-cols-4 gap-2 mb-4">
              {[
                { label: "Going", value: attendance.going, color: "text-emerald-400" },
                { label: "Maybe", value: attendance.maybe, color: "text-amber-400" },
                { label: "Not Going", value: attendance.not_going, color: "text-red-400" },
                { label: "Checked In", value: attendance.checked_in, color: "text-violet-400" },
              ].map(s => (
                <div key={s.label} className="bg-zinc-800 rounded-lg p-2 text-center">
                  <p className={`text-lg font-bold ${s.color}`}>{s.value}</p>
                  <p className="text-xs text-zinc-500">{s.label}</p>
                </div>
              ))}
            </div>
          )}

          {guests.length > 0 && (
            <div className="space-y-1">
              <p className="text-xs text-zinc-500 uppercase tracking-wider mb-2">Guest List ({guests.length})</p>
              <div className="max-h-48 overflow-y-auto space-y-1">
                {guests.map(g => (
                  <div key={g.event_guest_id} className="flex items-center justify-between text-xs px-2 py-1.5 rounded bg-zinc-800">
                    <span className="text-zinc-300">User #{g.user_id}</span>
                    {rsvpBadge(g.rsvp_status)}
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      )}

      {isOrganizer && (
        <ReminderModal
          open={showReminder}
          onClose={() => setShowReminder(false)}
          eventId={event.event_id}
        />
      )}
    </div>
  );
}

// ── Create Event Modal ────────────────────────────────────────────────────────
function CreateEventModal({ open, onClose, venues, onCreated }: {
  open: boolean; onClose: () => void; venues: VenueRead[]; onCreated: () => void;
}) {
  const [form, setForm] = useState({ title: "", description: "", event_date: "", capacity: "", rsvp_deadline: "", venue_id: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [k]: e.target.value }));

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault(); setError(""); setLoading(true);
    try {
      await eventsApi.create({
        title: form.title,
        description: form.description || null,
        event_date: new Date(form.event_date).toISOString(),
        capacity: form.capacity ? parseInt(form.capacity) : null,
        rsvp_deadline: form.rsvp_deadline ? new Date(form.rsvp_deadline).toISOString() : null,
        venue_id: parseInt(form.venue_id),
      });
      onCreated();
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }

  return (
    <Modal open={open} onClose={onClose} title="Create Event">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input label="Title" value={form.title} onChange={set("title")} required />
        <Textarea label="Description" value={form.description} onChange={set("description")} />
        <Input label="Event Date" type="datetime-local" value={form.event_date} onChange={set("event_date")} required />
        <Input label="RSVP Deadline" type="datetime-local" value={form.rsvp_deadline} onChange={set("rsvp_deadline")} />
        <Input label="Capacity" type="number" value={form.capacity} onChange={set("capacity")} />
        <Select
          label="Venue"
          value={form.venue_id}
          onChange={set("venue_id")}
          required
          options={[
            { value: "", label: "Select venue..." },
            ...venues.map(v => ({ value: String(v.venue_id), label: `${v.name ?? v.city} — ${v.address}` })),
          ]}
        />
        {error && <Alert message={error} />}
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} type="button">Cancel</Button>
          <Button type="submit" loading={loading}>Create Event</Button>
        </div>
      </form>
    </Modal>
  );
}

// ── Edit Event Modal ──────────────────────────────────────────────────────────
function EditEventModal({ open, onClose, event, venues, onUpdated }: {
  open: boolean; onClose: () => void; event: EventRead; venues: VenueRead[]; onUpdated: (e: EventRead) => void;
}) {
  const [form, setForm] = useState({
    title: event.title ?? "",
    description: event.description ?? "",
    event_date: event.event_date ? new Date(event.event_date).toISOString().slice(0, 16) : "",
    capacity: event.capacity != null ? String(event.capacity) : "",
    rsvp_deadline: event.rsvp_deadline ? new Date(event.rsvp_deadline).toISOString().slice(0, 16) : "",
    venue_id: event.venue_id != null ? String(event.venue_id) : "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm(f => ({ ...f, [k]: e.target.value }));

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault(); setError(""); setLoading(true);
    try {
      const updated = await eventsApi.patch(event.event_id, {
        title: form.title || undefined,
        description: form.description || null,
        event_date: form.event_date ? new Date(form.event_date).toISOString() : undefined,
        capacity: form.capacity ? parseInt(form.capacity) : null,
        rsvp_deadline: form.rsvp_deadline ? new Date(form.rsvp_deadline).toISOString() : null,
        venue_id: form.venue_id ? parseInt(form.venue_id) : undefined,
      });
      onUpdated(updated);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }

  return (
    <Modal open={open} onClose={onClose} title="Edit Event">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input label="Title" value={form.title} onChange={set("title")} />
        <Textarea label="Description" value={form.description} onChange={set("description")} />
        <Input label="Event Date" type="datetime-local" value={form.event_date} onChange={set("event_date")} />
        <Input label="RSVP Deadline" type="datetime-local" value={form.rsvp_deadline} onChange={set("rsvp_deadline")} />
        <Input label="Capacity" type="number" value={form.capacity} onChange={set("capacity")} />
        <Select
          label="Venue"
          value={form.venue_id}
          onChange={set("venue_id")}
          options={[
            { value: "", label: "Select venue..." },
            ...venues.map(v => ({ value: String(v.venue_id), label: `${v.name ?? v.city} — ${v.address}` })),
          ]}
        />
        {error && <Alert message={error} />}
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} type="button">Cancel</Button>
          <Button type="submit" loading={loading}>Save Changes</Button>
        </div>
      </form>
    </Modal>
  );
}

// ── Reminder Modal ────────────────────────────────────────────────────────────
function ReminderModal({ open, onClose, eventId }: { open: boolean; onClose: () => void; eventId: number }) {
  const [form, setForm] = useState<{ reminder_type: "email" | "sms" | "push"; scheduled_time: string }>({
    reminder_type: "email", scheduled_time: ""
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault(); setError(""); setSuccess(""); setLoading(true);
    try {
      await remindersApi.schedule({
        event_id: eventId,
        reminder_type: form.reminder_type,
        scheduled_time: new Date(form.scheduled_time).toISOString(),
      });
      setSuccess("Reminder scheduled!");
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }

  return (
    <Modal open={open} onClose={onClose} title="Schedule Reminder">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Select
          label="Type"
          value={form.reminder_type}
          onChange={e => setForm(f => ({ ...f, reminder_type: e.target.value as any }))}
          options={[
            { value: "email", label: "Email" },
            { value: "sms", label: "SMS" },
            { value: "push", label: "Push" },
          ]}
        />
        <Input label="Scheduled Time" type="datetime-local" value={form.scheduled_time}
          onChange={e => setForm(f => ({ ...f, scheduled_time: e.target.value }))} required />
        {error && <Alert message={error} />}
        {success && <Alert type="success" message={success} />}
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} type="button">Close</Button>
          <Button type="submit" loading={loading}>Schedule</Button>
        </div>
      </form>
    </Modal>
  );
}
