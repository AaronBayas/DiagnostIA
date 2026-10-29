import { ClipboardList, LayoutDashboard, PlusCircle, UserRound, Users, Wrench } from "lucide-react";
import { lazy, Suspense, type ReactNode } from "react";
import { createBrowserRouter, Navigate } from "react-router";

import { Cargando } from "@/design-system";

import { AppShell, type ItemMenu } from "./AppShell";
import ErrorRuta from "@/features/shared/ErrorRuta";

import { RedireccionInicio, RutaProtegida } from "./sesion";

const Login = lazy(() => import("@/features/auth/Login"));
const CambiarContrasena = lazy(() => import("@/features/auth/CambiarContrasena"));
const RecuperarContrasena = lazy(() => import("@/features/auth/RecuperarContrasena"));
const RestablecerContrasena = lazy(() => import("@/features/auth/RestablecerContrasena"));
const DashboardAdmin = lazy(() => import("@/features/admin/Dashboard"));
const TicketsAdmin = lazy(() => import("@/features/admin/Tickets"));
const DetalleAdmin = lazy(() => import("@/features/admin/DetalleTicket"));
const Tecnicos = lazy(() => import("@/features/admin/Tecnicos"));
const Perfil = lazy(() => import("@/features/shared/Perfil"));
const DashboardTecnico = lazy(() => import("@/features/tecnico/Dashboard"));
const MisTickets = lazy(() => import("@/features/tecnico/MisTickets"));
const NuevoIngreso = lazy(() => import("@/features/tecnico/NuevoIngreso"));
const IngresoCreado = lazy(() => import("@/features/tecnico/IngresoCreado"));
const DetalleTecnico = lazy(() => import("@/features/tecnico/DetalleTicket"));
const Seguimiento = lazy(() => import("@/features/publico/Seguimiento"));
const Resultado = lazy(() => import("@/features/publico/Resultado"));
const ConfirmarIngreso = lazy(() => import("@/features/publico/ConfirmarIngreso"));
const Terminos = lazy(() => import("@/features/publico/Terminos"));
const NoEncontrada = lazy(() => import("@/features/shared/NoEncontrada"));

function Diferida({ children }: { children: ReactNode }) {
  return <Suspense fallback={<Cargando />}>{children}</Suspense>;
}

const MENU_ADMIN: ItemMenu[] = [
  { a: "/admin", texto: "Panel de control", icono: LayoutDashboard, exacto: true },
  { a: "/admin/tickets", texto: "Tickets", icono: ClipboardList, contador: true },
  { a: "/admin/tecnicos", texto: "Técnicos", icono: Users },
  { a: "/admin/perfil", texto: "Perfil", icono: UserRound },
];

const MENU_TECNICO: ItemMenu[] = [
  { a: "/tecnico", texto: "Panel de control", icono: LayoutDashboard, exacto: true },
  { a: "/tecnico/tickets", texto: "Mis tickets", icono: Wrench, contador: true },
  { a: "/tecnico/nuevo-ingreso", texto: "Nuevo ingreso", icono: PlusCircle },
  { a: "/tecnico/perfil", texto: "Perfil", icono: UserRound },
];

function tituloAdmin(ruta: string): string {
  const ticket = ruta.match(/^\/admin\/tickets\/([^/]+)/);
  if (ticket) return `Ticket ${ticket[1]}`;
  if (ruta.startsWith("/admin/tickets")) return "Tickets";
  if (ruta.startsWith("/admin/tecnicos")) return "Técnicos";
  if (ruta.startsWith("/admin/perfil")) return "Perfil";
  return "Dashboard";
}

function tituloTecnico(ruta: string): string {
  const ticket = ruta.match(/^\/tecnico\/tickets\/([^/]+)/);
  if (ticket) return `Ticket ${ticket[1]}`;
  if (ruta.startsWith("/tecnico/tickets")) return "Mis tickets";
  if (ruta.startsWith("/tecnico/nuevo-ingreso")) return "Nuevo ingreso";
  if (ruta.startsWith("/tecnico/ingreso-creado")) return "Ingreso registrado";
  if (ruta.startsWith("/tecnico/perfil")) return "Perfil";
  return "Dashboard";
}

export const router = createBrowserRouter([
  {
    errorElement: <ErrorRuta />,
    children: [
  { path: "/", element: <RedireccionInicio /> },
  { path: "/login", element: <Diferida><Login /></Diferida> },
  { path: "/cambiar-contrasena", element: <Diferida><CambiarContrasena /></Diferida> },
  { path: "/recuperar-contrasena", element: <Diferida><RecuperarContrasena /></Diferida> },
  { path: "/restablecer-contrasena", element: <Diferida><RestablecerContrasena /></Diferida> },
  {
    path: "/admin",
    element: (
      <RutaProtegida rol="ADMINISTRADOR">
        <AppShell rol="admin" subtitulo="Administrador" menu={MENU_ADMIN} titulo={tituloAdmin} />
      </RutaProtegida>
    ),
    children: [
      { index: true, element: <Diferida><DashboardAdmin /></Diferida> },
      { path: "tickets", element: <Diferida><TicketsAdmin /></Diferida> },
      { path: "tickets/:codigo/:pestana?", element: <Diferida><DetalleAdmin /></Diferida> },
      { path: "tecnicos", element: <Diferida><Tecnicos /></Diferida> },
      { path: "perfil", element: <Diferida><Perfil /></Diferida> },
    ],
  },
  {
    path: "/tecnico",
    element: (
      <RutaProtegida rol="TECNICO">
        <AppShell rol="tecnico" subtitulo="Técnico" menu={MENU_TECNICO} titulo={tituloTecnico} />
      </RutaProtegida>
    ),
    children: [
      { index: true, element: <Diferida><DashboardTecnico /></Diferida> },
      { path: "tickets", element: <Diferida><MisTickets /></Diferida> },
      { path: "tickets/:codigo/:pestana?", element: <Diferida><DetalleTecnico /></Diferida> },
      { path: "nuevo-ingreso", element: <Diferida><NuevoIngreso /></Diferida> },
      { path: "ingreso-creado/:codigo", element: <Diferida><IngresoCreado /></Diferida> },
      { path: "perfil", element: <Diferida><Perfil /></Diferida> },
    ],
  },
  { path: "/seguimiento", element: <Diferida><Seguimiento /></Diferida> },
  { path: "/seguimiento/estado", element: <Diferida><Resultado /></Diferida> },
  { path: "/confirmar-ingreso/:token", element: <Diferida><ConfirmarIngreso /></Diferida> },
  { path: "/terminos", element: <Diferida><Terminos /></Diferida> },
  { path: "/inicio", element: <Navigate to="/" replace /> },
  { path: "*", element: <Diferida><NoEncontrada /></Diferida> },
    ],
  },
]);
