import { redirect } from "next/navigation";

// La home redirige al cotizador (única experiencia del MVP por ahora).
export default function Home() {
  redirect("/seguros");
}
