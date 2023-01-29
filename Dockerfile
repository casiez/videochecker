FROM debian:bullseye-slim

ARG BUILD_DATE

LABEL maintainer="Géry Casiez <gery.casiez@univ-lille.fr>" \
	  description="Video checker" \
	  version="1.0" \
	  org.label-schema.build-date=$BUILD_DATE

# Apache ENVs
ENV APACHE_RUN_USER www-data
ENV APACHE_RUN_GROUP www-data
ENV APACHE_LOCK_DIR /var/lock/apache2
ENV APACHE_LOG_DIR /var/log/apache2
ENV APACHE_PID_FILE /var/run/apache2/apache2.pid
ENV APACHE_SERVER_NAME localhost

RUN apt-get update && apt-get install -y \
	apt-utils \ 
	apt-transport-https \
	ca-certificates \
	apache2 \
	systemd \
	apt-utils \
	python3 \
	vim \
	ffmpeg 

#	 \
#	--no-install-recommends \
#	&& rm -rf /var/lib/apt/lists/*

# Copy files
COPY dockerfiles/000-default.conf /etc/apache2/sites-available/
#COPY . /var/www/videochecker/
#RUN chown -R www-data:www-data /var/www/videochecker

RUN ln -s /etc/apache2/mods-available/cgi.load /etc/apache2/mods-enabled/

# Expose Apache
EXPOSE 80

# Launch Apache
CMD ["/usr/sbin/apache2ctl", "-DFOREGROUND"]