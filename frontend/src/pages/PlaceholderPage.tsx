// Temporary page for every route. Each one is replaced by a real page in its own phase.
export default function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-xl font-semibold text-slate-800">{title}</h2>
      <p className="mt-2 text-sm text-slate-500">This page will be built in a later phase.</p>
    </div>
  );
}
