import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { isAuthenticated, email, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <nav className="border-b border-border bg-panel">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        <Link to="/" className="text-lg font-semibold text-white">
          AI Cloud Cost Detective
        </Link>
        {isAuthenticated && (
          <div className="flex items-center gap-6 text-sm">
            <Link to="/" className="text-gray-300 hover:text-white">
              Dashboard
            </Link>
            <Link to="/history" className="text-gray-300 hover:text-white">
              History
            </Link>
            <span className="text-gray-500">{email}</span>
            <button
              onClick={handleLogout}
              className="rounded-md border border-border px-3 py-1.5 text-gray-300 hover:border-accent hover:text-white"
            >
              Log out
            </button>
          </div>
        )}
      </div>
    </nav>
  );
}
