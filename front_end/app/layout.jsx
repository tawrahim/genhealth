export const metadata = {
  title: 'GenHealth UI',
  description: 'Frontend for GenHealth API',
};

import './globals.css';
import ThemeProvider from '../components/ThemeProvider';
import Header from '../components/Header';

export default function RootLayout({ children }) {
  return (
    <html suppressHydrationWarning>
      <body>
        <ThemeProvider>
          <Header />
          <main className="max-w-5xl mx-auto p-4">{children}</main>
        </ThemeProvider>
      </body>
    </html>
  );
}

