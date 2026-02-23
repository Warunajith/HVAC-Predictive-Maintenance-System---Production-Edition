# 🚀 Production Deployment Checklist

Complete checklist for deploying the HVAC Predictive Maintenance System to production.

## 📋 Pre-Deployment

### System Requirements
- [ ] Docker 20.10+ installed
- [ ] Docker Compose 2.0+ installed  
- [ ] Minimum 8GB RAM available
- [ ] Minimum 20GB disk space free
- [ ] Network ports 8000, 8501, 5432 available

### Files Checklist
- [ ] All frontend files in `frontend/` directory
- [ ] All backend files in `backend/` directory
- [ ] Core ML pipeline files in root directory
- [ ] `docker-compose.yml` present
- [ ] `init-db.sql` present
- [ ] `.env.example` present
- [ ] `Makefile` present
- [ ] `startup.sh` executable

### Configuration
- [ ] Copy `.env.example` to `.env`
- [ ] Generate secure `SECRET_KEY` (64 characters)
- [ ] Set strong `DB_PASSWORD`
- [ ] Update `API_BASE_URL` if needed
- [ ] Configure `USE_GPU` appropriately
- [ ] Review and adjust `config.py` if needed

## 🔧 Initial Setup

### 1. Environment Setup
```bash
# Generate secure keys
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(64))" >> .env
python3 -c "import secrets; print('DB_PASSWORD=' + secrets.token_urlsafe(32))" >> .env

# Verify .env file
cat .env
```

- [ ] SECRET_KEY generated and set
- [ ] DB_PASSWORD generated and set
- [ ] All required variables present

### 2. Build Docker Images
```bash
docker-compose build --no-cache
```

- [ ] Frontend image built successfully
- [ ] Backend image built successfully
- [ ] PostgreSQL image pulled
- [ ] No build errors

### 3. Start Services
```bash
docker-compose up -d
```

- [ ] All containers started
- [ ] No startup errors
- [ ] Containers remain running

### 4. Verify Services
```bash
# Check container status
docker-compose ps

# Check backend health
curl http://localhost:8000/health

# Check frontend health  
curl http://localhost:8501/_stcore/health

# Check database
docker-compose exec postgres pg_isready -U postgres
```

- [ ] Backend responds with `{"status": "healthy"}`
- [ ] Frontend health check passes
- [ ] Database is ready

### 5. Test User Registration
- [ ] Open http://localhost:8501
- [ ] Register test user successfully
- [ ] Login with test credentials
- [ ] Dashboard loads correctly

### 6. Test File Upload
- [ ] Prepare test CSV file
- [ ] Upload file successfully
- [ ] Pipeline starts
- [ ] Can monitor progress

### 7. Test Complete Pipeline
- [ ] Data preprocessing completes
- [ ] Model training completes
- [ ] Forecasting completes
- [ ] Results displayed correctly
- [ ] Can download predictions

## 🔒 Security Hardening

### Authentication
- [ ] Change all default passwords
- [ ] SECRET_KEY is random and secure
- [ ] JWT token expiration configured
- [ ] Password complexity enforced

### Network Security
- [ ] Firewall configured
- [ ] Only necessary ports exposed
- [ ] Backend not directly accessible (only through frontend)
- [ ] Database not publicly accessible

### SSL/TLS (Production)
- [ ] SSL certificate obtained
- [ ] Nginx reverse proxy configured
- [ ] HTTPS enabled
- [ ] HTTP redirects to HTTPS

### Database Security
- [ ] PostgreSQL password changed
- [ ] Database backups enabled
- [ ] Connection encryption enabled
- [ ] Audit logging enabled

### Application Security
- [ ] Input validation in place
- [ ] SQL injection prevention verified
- [ ] XSS protection enabled
- [ ] CSRF protection enabled
- [ ] Rate limiting configured

## 📊 Monitoring Setup

### Application Monitoring
- [ ] Logging configured
- [ ] Log rotation enabled
- [ ] Error tracking setup
- [ ] Performance monitoring active

### Infrastructure Monitoring
- [ ] Container health checks working
- [ ] Resource usage monitoring
- [ ] Disk space alerts configured
- [ ] Memory usage alerts configured

### Backup Strategy
- [ ] Database backup script tested
- [ ] Backup schedule configured
- [ ] Backup storage configured
- [ ] Restore procedure documented and tested

## 🚀 Production Launch

### Final Checks
- [ ] All tests passing
- [ ] Documentation complete
- [ ] User guide available
- [ ] Admin credentials secured
- [ ] Rollback plan prepared

### Go-Live Steps
1. [ ] Schedule maintenance window
2. [ ] Notify users
3. [ ] Deploy to production
4. [ ] Verify all services
5. [ ] Monitor for issues
6. [ ] Confirm successful deployment

### Post-Launch
- [ ] Monitor logs for errors
- [ ] Check performance metrics
- [ ] Verify backup completion
- [ ] Document any issues
- [ ] Gather user feedback

## 📈 Performance Optimization

### Database
- [ ] Indices created on frequently queried columns
- [ ] Query performance analyzed
- [ ] Connection pooling configured
- [ ] Vacuuming scheduled

### Application
- [ ] Resource limits set appropriately
- [ ] Caching implemented where beneficial
- [ ] Static files optimized
- [ ] API response times acceptable

### Infrastructure
- [ ] Container resources optimized
- [ ] Horizontal scaling tested (if applicable)
- [ ] Load balancing configured (if needed)
- [ ] CDN configured for static assets (if needed)

## 🔄 Maintenance Procedures

### Regular Maintenance
- [ ] Weekly: Review logs and errors
- [ ] Weekly: Check disk space
- [ ] Weekly: Verify backups
- [ ] Monthly: Update dependencies
- [ ] Monthly: Security audit
- [ ] Quarterly: Performance review

### Update Procedure
```bash
# 1. Backup database
make backup

# 2. Pull updates
git pull origin main

# 3. Rebuild images
docker-compose build

# 4. Update services
docker-compose up -d

# 5. Verify health
make health
```

- [ ] Update procedure documented
- [ ] Rollback procedure documented
- [ ] Team trained on procedures

## 📞 Support & Escalation

### Support Resources
- [ ] Documentation accessible
- [ ] Admin guide created
- [ ] Troubleshooting guide available
- [ ] Emergency contacts documented

### Escalation Path
- [ ] Level 1: Application logs
- [ ] Level 2: Container restart
- [ ] Level 3: Service restart
- [ ] Level 4: System rollback
- [ ] Level 5: Emergency contact

## ✅ Sign-Off

### Pre-Production
- [ ] Development team approval
- [ ] QA team approval
- [ ] Security team approval
- [ ] Operations team approval

### Production
- [ ] Deployment successful
- [ ] All checks passed
- [ ] Monitoring active
- [ ] Backups verified
- [ ] Team notified

---

## 🎯 Quick Start Commands

```bash
# Initial setup
./startup.sh

# Or manually:
make setup
make build
make up
make health

# View logs
make logs

# Backup database
make backup

# Stop services
make down

# Clean restart
make clean
make build
make up
```

---

## 📚 Additional Resources

- **System Overview**: See `SYSTEM_README.md`
- **Docker Guide**: See `DOCKER_SETUP.md`
- **Deployment Guide**: See `DEPLOYMENT.md`
- **Quick Start**: See `QUICKSTART.md`
- **API Documentation**: http://localhost:8000/docs

---

## 🆘 Emergency Procedures

### System Down
```bash
# 1. Check logs
docker-compose logs

# 2. Check containers
docker-compose ps

# 3. Restart services
docker-compose restart

# 4. If still failing, full restart
docker-compose down
docker-compose up -d
```

### Database Issues
```bash
# 1. Check database logs
docker-compose logs postgres

# 2. Verify database is up
docker-compose exec postgres pg_isready -U postgres

# 3. If corrupted, restore from backup
docker-compose down
docker volume rm hvac-predictive-maintenance_postgres_data
docker-compose up -d
# Restore from backup
make restore
```

### Performance Issues
```bash
# 1. Check resource usage
docker stats

# 2. Check logs for errors
make logs

# 3. Restart specific service
docker-compose restart backend

# 4. Scale if needed (Docker Swarm)
docker service scale hvac_backend=3
```

---

**Deployment Date**: _______________  
**Deployed By**: _______________  
**Verified By**: _______________  
**Sign-Off**: _______________  

---

**Status**: ✅ Ready for Production
