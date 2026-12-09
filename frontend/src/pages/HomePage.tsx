import { ArrowRight, BellRing, LineChart, Search, ShieldCheck } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Badge, Button, Card, CardContent } from "@/components/ui";

const FEATURES = [
  {
    icon: LineChart,
    title: "Verify every discount",
    description:
      "See 90-day and all-time low prices before you buy so inflated list prices never fool you.",
  },
  {
    icon: ShieldCheck,
    title: "Compare total landed cost",
    description:
      "Check item price, shipping fees, seller ratings, and live stock side by side across stores.",
  },
  {
    icon: BellRing,
    title: "Set your own target price",
    description:
      "Tell us what you are willing to pay and get an alert the moment a trusted retailer matches it.",
  },
];

export function HomePage() {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  function handleSearch(event: FormEvent) {
    event.preventDefault();
    const trimmed = query.trim();
    navigate(trimmed ? `/explore?q=${encodeURIComponent(trimmed)}` : "/explore");
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
      <section className="mx-auto max-w-3xl text-center">
        <Badge variant="success">Transparent Price Intelligence</Badge>
        <h1 className="mt-4 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl dark:text-white">
          Find the right product without spending hours comparing prices.
        </h1>
        <p className="mt-4 text-lg text-slate-600 dark:text-slate-300">
          Compare offers across trusted retailers, check whether a sale is genuinely low, and let
          our price-drop alerts do the waiting for you.
        </p>

        <form onSubmit={handleSearch} className="mt-8 flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search headphones, laptops, monitors, or paste a model number..."
              aria-label="Search products"
              className="w-full rounded-lg border border-slate-300 bg-white py-3 pr-4 pl-10 text-sm text-slate-900 shadow-sm focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            />
          </div>
          <Button type="submit" size="lg">
            Compare prices
            <ArrowRight className="h-4 w-4" />
          </Button>
        </form>
      </section>

      <section className="mt-16 grid gap-6 md:grid-cols-3">
        {FEATURES.map((feature) => {
          const Icon = feature.icon;
          return (
            <Card key={feature.title}>
              <CardContent>
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="mt-4 text-base font-semibold text-slate-900 dark:text-white">
                  {feature.title}
                </h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                  {feature.description}
                </p>
              </CardContent>
            </Card>
          );
        })}
      </section>
    </div>
  );
}
