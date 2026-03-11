import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider, theme } from 'antd';
import { Provider } from 'react-redux';
import { store } from '@/store/index';
import { useAppDispatch, useAppSelector } from '@/hooks/useAppDispatch';
import { fetchCurrentUser } from '@/store/slices/authSlice';
import AppLayout from '@/components/AppLayout';
import LoginPage from '@/pages/auth/LoginPage';
import DashboardPage from '@/pages/dashboard/DashboardPage';
import IPAMPage from '@/pages/ipam/IPAMPage';
import ProvisioningPage from '@/pages/provisioning/ProvisioningPage';
import CompliancePage from '@/pages/compliance/CompliancePage';
import PipelinesPage from '@/pages/pipelines/PipelinesPage';

import 'antd/dist/reset.css';
import 'bootstrap/dist/css/bootstrap.min.css';

const PrivateRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { accessToken } = useAppSelector((s) => s.auth);
  return accessToken ? <>{children}</> : <Navigate to="/login" replace />;
};

const AppRoutes: React.FC = () => {
  const dispatch = useAppDispatch();
  const { accessToken } = useAppSelector((s) => s.auth);

  useEffect(() => {
    if (accessToken) {
      dispatch(fetchCurrentUser());
    }
  }, [accessToken, dispatch]);

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <PrivateRoute>
            <AppLayout />
          </PrivateRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="ipam" element={<IPAMPage />} />
        <Route path="provisioning" element={<ProvisioningPage />} />
        <Route path="compliance" element={<CompliancePage />} />
        <Route path="pipelines" element={<PipelinesPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
};

const App: React.FC = () => (
  <Provider store={store}>
    <ConfigProvider
      theme={{
        algorithm: theme.defaultAlgorithm,
        token: {
          colorPrimary: '#1677ff',
          borderRadius: 8,
          fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        },
      }}
    >
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </ConfigProvider>
  </Provider>
);

export default App;
