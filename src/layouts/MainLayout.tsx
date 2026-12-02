import { Navigate, Outlet } from "react-router-dom";
import Sidebar from "../components/widgets/Sidebar";
import TopBar from "../components/widgets/TopBar";
import { useAuth } from "../contexts/AuthContext";
import { DashboardProvider } from "../contexts/DashboardContext";

export default function MainLayout() {
  const { loading, authenticated } = useAuth();
  if (loading) return <p role="status">Checking session…</p>;
  if (!authenticated) return <Navigate to="/login" replace />;

  return (
    <DashboardProvider>
      <div className="flex min-h-screen bg-[#060B14] text-white">
        <Sidebar />
        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar />
          <main className="flex-1 overflow-y-auto p-8">
            <Outlet />
          </main>
        </div>
      </div>
    </DashboardProvider>
  );
}
