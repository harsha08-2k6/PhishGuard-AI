import { Navbar } from './Navbar';
import { Sidebar } from './Sidebar';

export function AppLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col bg-bg-primary text-text-primary">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 overflow-auto">{children}</main>
      </div>
    </div>
  );
}