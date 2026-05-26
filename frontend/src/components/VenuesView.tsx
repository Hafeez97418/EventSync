import { useState, useEffect } from "react";
import { venuesApi } from "../library/api";
import type { VenueRead, VenueReviews } from "../types";
import { Button, Input, Textarea, Modal, Alert, Card, SectionHeader, Spinner, Badge, StarRating } from "./ui";

export default function VenuesView({ currentUserId }: { currentUserId: number | null }) {
  const [venues, setVenues] = useState<VenueRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<VenueRead | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  useEffect(() => {
    venuesApi.list()
      .then(v => setVenues(v))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div className="lg:col-span-1 flex flex-col gap-3">
        <SectionHeader
          title="Venues"
          action={currentUserId !== null && <Button size="sm" onClick={() => setShowCreate(true)}>+ New</Button>}
        />
        {error && <Alert message={error} />}
        {loading ? <Spinner /> : (
          <div className="space-y-2 overflow-y-auto">
            {venues.length === 0 && <p className="text-sm text-zinc-500 text-center py-8">No venues found.</p>}
            {venues.map(v => (
              <Card
                key={v.venue_id}
                className={`cursor-pointer hover:border-violet-600 transition-colors ${selected?.venue_id === v.venue_id ? "border-violet-600" : ""}`}
                onClick={() => setSelected(v)}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-zinc-100 truncate">{v.name ?? "Unnamed Venue"}</p>
                    <p className="text-xs text-zinc-500 truncate">{v.address}, {v.city}</p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="text-xs text-zinc-500">Cap: {v.capacity}</p>
                    {currentUserId !== null && v.user_id === currentUserId && <Badge label="Mine" variant="success" />}
                    {v.price_range && <Badge label={v.price_range} variant="info" />}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      <div className="lg:col-span-2">
        {selected ? (
          <VenueDetail
            venue={selected}
            currentUserId={currentUserId}
            onUpdated={(updated) => {
              setVenues(vs => vs.map(v => v.venue_id === updated.venue_id ? updated : v));
              setSelected(updated);
            }}
            onDeleted={(venueId) => {
              setVenues(vs => vs.filter(v => v.venue_id !== venueId));
              setSelected(null);
            }}
          />
        ) : (
          <div className="flex items-center justify-center h-64 text-zinc-600 text-sm border border-dashed border-zinc-800 rounded-xl">
            Select a venue to view details
          </div>
        )}
      </div>

      <CreateVenueModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        onCreated={(v) => { setVenues(vs => [...vs, v]); setShowCreate(false); }}
      />
    </div>
  );
}

function VenueDetail({ venue, currentUserId, onUpdated, onDeleted }: {
  venue: VenueRead;
  currentUserId: number | null;
  onUpdated: (venue: VenueRead) => void;
  onDeleted: (venueId: number) => void;
}) {
  const [availDate, setAvailDate] = useState("");
  const [availability, setAvailability] = useState<any>(null);
  const [availLoading, setAvailLoading] = useState(false);
  const [reviews, setReviews] = useState<VenueReviews | null>(null);
  const [reviewsLoading, setReviewsLoading] = useState(false);
  const [rating, setRating] = useState(0);
  const [review, setReview] = useState("");
  const [ratingLoading, setRatingLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showEdit, setShowEdit] = useState(false);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const isOwner = currentUserId !== null && venue.user_id === currentUserId;
  const isAuthenticated = currentUserId !== null;
  const ownershipMessage = venue.user_id === null
    ? "This venue has no owner assigned yet."
    : "Only the venue owner can edit or delete it.";

  async function checkAvailability() {
    if (!availDate) return;
    setAvailLoading(true); setAvailability(null);
    try { setAvailability(await venuesApi.checkAvailability(venue.venue_id, availDate)); }
    catch (e: any) { setError(e.message); }
    finally { setAvailLoading(false); }
  }

  async function loadReviews() {
    setReviewsLoading(true);
    try { setReviews(await venuesApi.getReviews(venue.venue_id)); }
    catch (e: any) { setError(e.message); }
    finally { setReviewsLoading(false); }
  }

  async function submitRating(e: React.FormEvent) {
    e.preventDefault(); setError(""); setSuccess("");
    if (!rating) { setError("Please select a rating."); return; }
    setRatingLoading(true);
    try {
      await venuesApi.addRating(venue.venue_id, rating, review || null);
      setSuccess("Rating submitted!");
      setRating(0); setReview("");
      loadReviews();
    } catch (e: any) { setError(e.message); }
    finally { setRatingLoading(false); }
  }

  async function deleteVenue() {
    if (!confirm("Delete this venue? Events using it will keep their event details but lose the venue link.")) return;
    setError(""); setSuccess(""); setDeleteLoading(true);
    try {
      await venuesApi.delete(venue.venue_id);
      onDeleted(venue.venue_id);
    } catch (e: any) { setError(e.message); }
    finally { setDeleteLoading(false); }
  }

  return (
    <div className="space-y-4">
      <Card>
        <div className="flex items-start justify-between gap-3 mb-1">
          <h2 className="text-lg font-semibold text-zinc-100">{venue.name ?? "Unnamed Venue"}</h2>
          {isAuthenticated && (
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="secondary"
                disabled={!isOwner}
                title={isOwner ? "Edit venue" : ownershipMessage}
                onClick={() => setShowEdit(true)}
              >
                Edit
              </Button>
              <Button
                size="sm"
                variant="danger"
                disabled={!isOwner}
                loading={deleteLoading}
                title={isOwner ? "Delete venue" : ownershipMessage}
                onClick={deleteVenue}
              >
                Delete
              </Button>
            </div>
          )}
        </div>
        <p className="text-sm text-zinc-400 mb-3">{venue.address}, {venue.city}</p>
        <div className="grid grid-cols-3 gap-3 text-xs">
          <div>
            <p className="text-zinc-500 uppercase tracking-wider mb-0.5">Capacity</p>
            <p className="text-zinc-200">{venue.capacity}</p>
          </div>
          {venue.price_range && (
            <div>
              <p className="text-zinc-500 uppercase tracking-wider mb-0.5">Price Range</p>
              <p className="text-zinc-200">{venue.price_range}</p>
            </div>
          )}
          <div>
            <p className="text-zinc-500 uppercase tracking-wider mb-0.5">Coordinates</p>
            <p className="text-zinc-200">{venue.latitude.toFixed(4)}, {venue.longitude.toFixed(4)}</p>
          </div>
        </div>
        {error && <Alert message={error} className="mt-3" />}
      </Card>

      {/* Availability */}
      <Card>
        <SectionHeader title="Availability Checker" />
        <div className="flex gap-2">
          <Input type="date" value={availDate} onChange={e => setAvailDate(e.target.value)} className="flex-1" />
          <Button size="sm" loading={availLoading} onClick={checkAvailability}>Check</Button>
        </div>
        {availability && (
          <div className="mt-3">
            <Badge
              label={availability.is_available ? "Available" : "Unavailable"}
              variant={availability.is_available ? "success" : "danger"}
            />
            {availability.conflicts?.length > 0 && (
              <div className="mt-2 space-y-1">
                {availability.conflicts.map((c: any) => (
                  <p key={c.event_id} className="text-xs text-zinc-500">
                    Event #{c.event_id}: {c.title} on {c.event_date?.slice(0, 10)}
                  </p>
                ))}
              </div>
            )}
          </div>
        )}
      </Card>

      {/* Reviews */}
      <Card>
        <div className="flex items-center justify-between mb-3">
          <SectionHeader title="Reviews" />
          <Button size="sm" variant="secondary" loading={reviewsLoading} onClick={loadReviews}>Load</Button>
        </div>
        {reviews && (
          <div>
            <div className="flex items-center gap-3 mb-3">
              <p className="text-2xl font-bold text-zinc-100">{reviews.average_rating?.toFixed(1) ?? "—"}</p>
              <p className="text-sm text-zinc-500">{reviews.rating_count} review{reviews.rating_count !== 1 ? "s" : ""}</p>
            </div>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {reviews.reviews.map(r => (
                <div key={r.rating_id} className="bg-zinc-800 rounded-lg p-3">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-amber-400 text-sm">{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</span>
                    <span className="text-xs text-zinc-500">User #{r.user_id}</span>
                  </div>
                  {r.review && <p className="text-xs text-zinc-300">{r.review}</p>}
                </div>
              ))}
            </div>
          </div>
        )}

        {isAuthenticated && (
          <form onSubmit={submitRating} className="mt-4 pt-4 border-t border-zinc-800 space-y-3">
            <p className="text-xs font-medium text-zinc-400 uppercase tracking-wider">Add Your Rating</p>
            <StarRating value={rating} onChange={setRating} />
            <Textarea placeholder="Leave a review (optional)" value={review} onChange={e => setReview(e.target.value)} />
            {success && <Alert type="success" message={success} />}
            <Button type="submit" size="sm" loading={ratingLoading}>Submit Rating</Button>
          </form>
        )}
      </Card>
      <EditVenueModal
        open={showEdit}
        venue={venue}
        onClose={() => setShowEdit(false)}
        onUpdated={(updated) => { onUpdated(updated); setShowEdit(false); }}
      />
    </div>
  );
}

function EditVenueModal({ open, venue, onClose, onUpdated }: {
  open: boolean; venue: VenueRead; onClose: () => void; onUpdated: (v: VenueRead) => void;
}) {
  const [form, setForm] = useState({
    name: venue.name ?? "",
    address: venue.address,
    city: venue.city,
    capacity: String(venue.capacity),
    latitude: String(venue.latitude),
    longitude: String(venue.longitude),
    price_range: venue.price_range ?? "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm(f => ({ ...f, [k]: e.target.value }));

  useEffect(() => {
    if (!open) return;
    setForm({
      name: venue.name ?? "",
      address: venue.address,
      city: venue.city,
      capacity: String(venue.capacity),
      latitude: String(venue.latitude),
      longitude: String(venue.longitude),
      price_range: venue.price_range ?? "",
    });
    setError("");
  }, [open, venue]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault(); setError(""); setLoading(true);
    try {
      const updated = await venuesApi.patch(venue.venue_id, {
        name: form.name || null,
        address: form.address,
        city: form.city,
        capacity: parseInt(form.capacity),
        latitude: parseFloat(form.latitude),
        longitude: parseFloat(form.longitude),
        price_range: form.price_range || null,
      });
      onUpdated(updated);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }

  return (
    <Modal open={open} onClose={onClose} title="Edit Venue">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input label="Name" value={form.name} onChange={set("name")} placeholder="Venue name" />
        <Input label="Address" value={form.address} onChange={set("address")} required placeholder="123 Main St" />
        <Input label="City" value={form.city} onChange={set("city")} required placeholder="San Francisco" />
        <Input label="Capacity" type="number" value={form.capacity} onChange={set("capacity")} required />
        <div className="grid grid-cols-2 gap-3">
          <Input label="Latitude" type="number" step="any" value={form.latitude} onChange={set("latitude")} required />
          <Input label="Longitude" type="number" step="any" value={form.longitude} onChange={set("longitude")} required />
        </div>
        <Input label="Price Range" value={form.price_range} onChange={set("price_range")} placeholder="$-$$$$" />
        {error && <Alert message={error} />}
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} type="button">Cancel</Button>
          <Button type="submit" loading={loading}>Save Changes</Button>
        </div>
      </form>
    </Modal>
  );
}

function CreateVenueModal({ open, onClose, onCreated }: {
  open: boolean; onClose: () => void; onCreated: (v: VenueRead) => void;
}) {
  const [form, setForm] = useState({ name: "", address: "", city: "", capacity: "", latitude: "", longitude: "", price_range: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm(f => ({ ...f, [k]: e.target.value }));

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault(); setError(""); setLoading(true);
    try {
      const v = await venuesApi.create({
        name: form.name || null,
        address: form.address,
        city: form.city,
        capacity: parseInt(form.capacity),
        latitude: parseFloat(form.latitude),
        longitude: parseFloat(form.longitude),
        price_range: form.price_range || null,
      });
      onCreated(v);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }

  return (
    <Modal open={open} onClose={onClose} title="Add Venue">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input label="Name" value={form.name} onChange={set("name")} placeholder="Venue name" />
        <Input label="Address" value={form.address} onChange={set("address")} required placeholder="123 Main St" />
        <Input label="City" value={form.city} onChange={set("city")} required placeholder="San Francisco" />
        <Input label="Capacity" type="number" value={form.capacity} onChange={set("capacity")} required />
        <div className="grid grid-cols-2 gap-3">
          <Input label="Latitude" type="number" step="any" value={form.latitude} onChange={set("latitude")} required />
          <Input label="Longitude" type="number" step="any" value={form.longitude} onChange={set("longitude")} required />
        </div>
        <Input label="Price Range" value={form.price_range} onChange={set("price_range")} placeholder="$–$$$$" />
        {error && <Alert message={error} />}
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} type="button">Cancel</Button>
          <Button type="submit" loading={loading}>Add Venue</Button>
        </div>
      </form>
    </Modal>
  );
}
