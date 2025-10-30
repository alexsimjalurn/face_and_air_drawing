import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ລະບົບການລົງເວລາໂດຍການຈໍາຮູ້ໜ້າ",
  description: "ລະບົບການລົງເວລາໂດຍການຈໍາຮູ້ໜ້າແບບເວລາຈິງ",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="lo">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Noto+Sans+Lao:wght@100..900&family=Phetsarath:wght@400;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}

