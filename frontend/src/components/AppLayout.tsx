import React, { useState } from 'react';
import {
  Layout, Menu, Avatar, Typography, Badge, Dropdown,
  Button, Space,
} from 'antd';
import {
  DashboardOutlined, CloudOutlined, ApartmentOutlined,
  SafetyOutlined, DeploymentUnitOutlined, SettingOutlined,
  LogoutOutlined, UserOutlined, BellOutlined,
  MenuFoldOutlined, MenuUnfoldOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation, Outlet } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '@/hooks/useAppDispatch';
import { logout } from '@/store/slices/authSlice';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const menuItems = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/ipam', icon: <ApartmentOutlined />, label: 'IPAM Manager' },
  { key: '/provisioning', icon: <CloudOutlined />, label: 'Provision Resources' },
  { key: '/compliance', icon: <SafetyOutlined />, label: 'Compliance' },
  { key: '/pipelines', icon: <DeploymentUnitOutlined />, label: 'Pipelines' },
];

const AppLayout: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const dispatch = useAppDispatch();
  const { user } = useAppSelector((s) => s.auth);
  const [collapsed, setCollapsed] = useState(false);

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        trigger={null}
        width={220}
        theme="dark"
        style={{
          background: '#0f172a',
          boxShadow: '2px 0 8px rgba(0,0,0,0.3)',
        }}
      >
        {/* Logo */}
        <div style={{
          padding: collapsed ? '20px 8px' : '20px 24px',
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          borderBottom: '1px solid rgba(255,255,255,0.08)',
        }}>
          <CloudOutlined style={{ fontSize: 24, color: '#1677ff' }} />
          {!collapsed && (
            <Text strong style={{ color: '#fff', fontSize: 18 }}>AutoCloud</Text>
          )}
        </div>

        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ background: '#0f172a', border: 'none', marginTop: 8 }}
        />

        <div style={{
          position: 'absolute',
          bottom: 24,
          left: 0,
          right: 0,
          padding: collapsed ? '0 8px' : '0 24px',
        }}>
          <Menu
            theme="dark"
            mode="inline"
            items={[{ key: '/settings', icon: <SettingOutlined />, label: 'Settings' }]}
            onClick={({ key }) => navigate(key)}
            style={{ background: '#0f172a', border: 'none' }}
          />
        </div>
      </Sider>

      <Layout>
        <Header style={{
          background: '#fff',
          padding: '0 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          boxShadow: '0 1px 4px rgba(0,0,0,0.1)',
          position: 'sticky',
          top: 0,
          zIndex: 100,
        }}>
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            style={{ fontSize: 16 }}
          />

          <Space>
            <Badge count={3} size="small">
              <Button type="text" icon={<BellOutlined style={{ fontSize: 18 }} />} />
            </Badge>

            <Dropdown
              menu={{
                items: [
                  { key: 'profile', icon: <UserOutlined />, label: 'Profile' },
                  { type: 'divider' },
                  {
                    key: 'logout',
                    icon: <LogoutOutlined />,
                    label: 'Sign Out',
                    onClick: () => { dispatch(logout()); navigate('/login'); },
                  },
                ],
              }}
              placement="bottomRight"
            >
              <Space style={{ cursor: 'pointer' }}>
                <Avatar style={{ background: '#1677ff' }}>
                  {user?.full_name?.[0] ?? 'U'}
                </Avatar>
                <div>
                  <Text strong style={{ fontSize: 13 }}>{user?.full_name ?? 'User'}</Text>
                  <br />
                  <Text type="secondary" style={{ fontSize: 11 }}>{user?.email}</Text>
                </div>
              </Space>
            </Dropdown>
          </Space>
        </Header>

        <Content style={{ padding: 24, background: '#f5f7fa', minHeight: 'calc(100vh - 64px)' }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default AppLayout;
