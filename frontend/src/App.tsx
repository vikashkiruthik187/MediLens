import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./lib/auth";
import { Navbar } from "./components/Navbar";
import { Footer } from "./components/Footer";
import { HomePage } from "./pages/HomePage";
import { ConfirmMatchPage } from "./pages/ConfirmMatchPage";
import { DrugDetailPage } from "./pages/DrugDetailPage";
import { InteractionsPage } from "./pages/InteractionsPage";
import { CabinetPage } from "./pages/CabinetPage";
import { HistoryPage } from "./pages/HistoryPage";
import { AuthPage } from "./pages/AuthPage";
import { AboutPage } from "./pages/AboutPage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="flex min-h-screen flex-col bg-canvas text-ink">
          <Navbar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/confirm" element={<ConfirmMatchPage />} />
              <Route path="/drugs/:id" element={<DrugDetailPage />} />
              <Route path="/interactions" element={<InteractionsPage />} />
              <Route path="/cabinet" element={<CabinetPage />} />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/auth" element={<AuthPage />} />
              <Route path="/about" element={<AboutPage />} />
            </Routes>
          </main>
          <Footer />
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
