import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileSearch, Layers, Scale, ShieldCheck, HandHeart, Search } from 'lucide-react';

export default function Home({ isAuthenticated, openInsuranceModal, openLoginModal }) {
  const navigate = useNavigate();

  const handleCTAClick = (route) => {
    if (isAuthenticated) {
      if (route === '/analyze') {
        openInsuranceModal();
      } else {
        navigate(route);
      }
    } else {
      openLoginModal();
    }
  };

  return (
    <div>
      {/* Hero Section */}
      <section style={{ backgroundColor: 'var(--bg-secondary)', padding: '2.5rem 0' }}>
        <div className="container" style={{ textAlign: 'center' }}>
          <h1 className="heading-xl" style={{ marginBottom: '1.5rem' }}>
            Decode the Clause.<br/>Defend the <span style={{ color: 'var(--primary-color)' }}>Claim.</span>
          </h1>
          <p className="text-body" style={{ fontSize: '1.125rem', marginBottom: '2.5rem', maxWidth: '800px', margin: '0 auto 2.5rem auto' }}>
            ClauseWise helps you understand policy fine print, uncover financial risks, and build stronger cases against unfair claim rejections, before hidden clauses cost you money.
          </p>


          <div style={{ marginBottom: '5rem' }}>

            
            {/* Understand & Choose Wisely Section */}
            <div style={{ marginBottom: '5rem' }}>
              <h3 className="heading-md" style={{ marginBottom: '2rem', fontWeight: 600 }}>Understand & Choose Wisely</h3>
              
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1.5rem', width: '100%' }}>
                {/* CTA 1: Analyze */}
                <div className="card" style={{ cursor: 'pointer', textAlign: 'center', padding: '1.5rem' }} onClick={() => handleCTAClick('/analyze')}>
                  <FileSearch size={32} color="var(--primary-color)" style={{ marginBottom: '1rem', margin: '0 auto' }} />
                  <h4 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '0.5rem' }}>Analyze Policy</h4>
                  <p className="text-sm" style={{ fontSize: '0.875rem' }}>Upload existing policies to calculate risk scores.</p>
                </div>

                {/* CTA 2: Compare */}
                <div className="card" style={{ cursor: 'pointer', textAlign: 'center', padding: '1.5rem' }} onClick={() => handleCTAClick('/compare')}>
                  <Layers size={32} color="var(--primary-color)" style={{ marginBottom: '1rem', margin: '0 auto' }} />
                  <h4 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '0.5rem' }}>Compare Policies</h4>
                  <p className="text-sm" style={{ fontSize: '0.875rem' }}>Put up to 3 policies side-by-side to find the winner.</p>
                </div>

                {/* CTA 3: Recommend */}
                <div className="card" style={{ cursor: 'pointer', textAlign: 'center', padding: '1.5rem' }} onClick={() => handleCTAClick('/recommend')}>
                  <Search size={32} color="var(--primary-color)" style={{ marginBottom: '1rem', margin: '0 auto' }} />
                  <h4 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '0.5rem' }}>Help Me Choose</h4>
                  <p className="text-sm" style={{ fontSize: '0.875rem' }}>Answer 3 questions and let our engine recommend.</p>
                </div>
              </div>
            </div>

            {/* Separator */}
            <div style={{ width: '40px', height: '3px', backgroundColor: 'var(--primary-color)', margin: '0 auto 3rem auto', borderRadius: '2px' }}></div>

            {/* Featured Section: Fight Rejection */}
            <div style={{ marginBottom: '4rem', textAlign: 'center' }}>
              <h3 className="heading-md" style={{ marginBottom: '1.5rem', fontWeight: 600 }}>Claim <span style={{ color: '#FA8072' }}>rejected</span>? Defend Your Rights.</h3>
              <div className="card" 
                style={{ 
                  maxWidth: '700px', 
                  margin: '0 auto', 
                  cursor: 'pointer', 
                  padding: '2.5rem',
                  border: '2px solid var(--primary-color)',
                  boxShadow: '0 20px 25px -5px rgba(16, 185, 129, 0.1), 0 10px 10px -5px rgba(16, 185, 129, 0.04)'
                }} 
                onClick={() => handleCTAClick('/dispute')}
              >
                <Scale size={48} color="var(--primary-color)" style={{ marginBottom: '1.5rem', margin: '0 auto' }} />
                <h4 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.75rem' }}>Fight Rejection</h4>
                <p className="text-body" style={{ fontSize: '1.05rem' }}>From unfair rejections to ambiguous policy wording, ClauseWise transforms your documents into evidence-backed legal grounds and stronger dispute petitions at just ₹499.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <div style={{ width: '100px', height: '4px', backgroundColor: 'var(--primary-color)', margin: '0 auto', borderRadius: '2px' }}></div>
      <section style={{ padding: '5rem 0', backgroundColor: 'var(--bg-secondary)' }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '4rem' }}>
            <h2 className="heading-lg" style={{ marginBottom: '1rem' }}>Why Trust ClauseWise?</h2>
            <p className="text-body" style={{ maxWidth: '600px', margin: '0 auto' }}>
              Unlike aggregators that rely on commissions, we are built fundamentally different. 
              Our focus is pure risk analysis.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '3rem' }}>
            <div style={{ display: 'flex', gap: '1.5rem' }}>
              <div style={{ backgroundColor: 'rgba(16, 185, 129, 0.1)', padding: '1rem', borderRadius: '50%', height: 'fit-content' }}>
                <ShieldCheck size={28} color="var(--primary-color)" />
              </div>
              <div>
                <h3 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: '0.5rem' }}>Clause-Level Risk Intelligence</h3>
                <p className="text-body">We decode exclusions, PED waiting periods, co-pay triggers, and room-rent penalties into measurable financial risk before they become claim shocks.</p>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '1.5rem' }}>
              <div style={{ backgroundColor: 'rgba(16, 185, 129, 0.1)', padding: '1rem', borderRadius: '50%', height: 'fit-content' }}>
                <Scale size={28} color="var(--primary-color)" />
              </div>
              <div>
                <h3 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: '0.5rem' }}>Built for Claim Defense</h3>
                <p className="text-body">From unfair rejections to ambiguous policy wording, ClauseWise transforms your documents into evidence-backed legal grounds and stronger dispute petitions.</p>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '1.5rem' }}>
              <div style={{ backgroundColor: 'rgba(16, 185, 129, 0.1)', padding: '1rem', borderRadius: '50%', height: 'fit-content' }}>
                <HandHeart size={28} color="var(--primary-color)" />
              </div>
              <div>
                <h3 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: '0.5rem' }}>Consumer-First</h3>
                <p className="text-body">No insurer bias. No sales incentives. Just neutral claim-risk analysis and dispute support designed to protect your money, not sell policies.</p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
