import React, { useState } from 'react';
import { Form, Input, Button, Alert, Card, Typography, Space } from 'antd';
import { LockOutlined, MailOutlined, CloudOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '@/hooks/useAppDispatch';
import { login, clearError } from '@/store/slices/authSlice';

const { Title, Text } = Typography;

const LoginPage: React.FC = () => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { loading, error, mfaRequired } = useAppSelector((s) => s.auth);
  const [form] = Form.useForm();

  const onFinish = async (values: { email: string; password: string; mfa_code?: string }) => {
    const result = await dispatch(login(values));
    if (login.fulfilled.match(result)) {
      navigate('/dashboard');
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%)',
    }}>
      <Card
        style={{ width: 440, borderRadius: 12, boxShadow: '0 25px 50px rgba(0,0,0,0.5)' }}
        styles={{ body: { padding: '40px 48px' } }}
      >
        <Space direction="vertical" align="center" style={{ width: '100%', marginBottom: 32 }}>
          <CloudOutlined style={{ fontSize: 48, color: '#1677ff' }} />
          <Title level={2} style={{ margin: 0 }}>AutoCloud</Title>
          <Text type="secondary">Enterprise Cloud Automation Platform</Text>
        </Space>

        {error && (
          <Alert
            type="error"
            message={error}
            closable
            onClose={() => dispatch(clearError())}
            style={{ marginBottom: 24 }}
          />
        )}

        <Form form={form} onFinish={onFinish} layout="vertical" size="large">
          <Form.Item
            name="email"
            label="Email"
            rules={[
              { required: true, message: 'Email is required' },
              { type: 'email', message: 'Enter a valid email' },
            ]}
          >
            <Input prefix={<MailOutlined />} placeholder="you@company.com" autoFocus />
          </Form.Item>

          <Form.Item
            name="password"
            label="Password"
            rules={[{ required: true, message: 'Password is required' }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="Password" />
          </Form.Item>

          {mfaRequired && (
            <Form.Item
              name="mfa_code"
              label="MFA Code"
              rules={[{ required: true, message: 'Enter your 6-digit code' }]}
            >
              <Input placeholder="6-digit TOTP code" maxLength={8} />
            </Form.Item>
          )}

          <Form.Item style={{ marginTop: 8 }}>
            <Button type="primary" htmlType="submit" loading={loading} block>
              {mfaRequired ? 'Verify MFA' : 'Sign In'}
            </Button>
          </Form.Item>
        </Form>

        <div style={{ textAlign: 'center', marginTop: 16 }}>
          <Text type="secondary" style={{ fontSize: 12 }}>
            SOC 2 Certified · CIS Compliant · NIST 800-53
          </Text>
        </div>
      </Card>
    </div>
  );
};

export default LoginPage;
